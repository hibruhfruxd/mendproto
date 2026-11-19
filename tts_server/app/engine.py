"""Voice engine: the single swap point for the TTS model.

Engine backends
---------------
transformers
    In-process MOSS-TTS-v1.5 (8B, MossTTSDelay) using the official Hugging
    Face quick-start code path. Best quality. Officially documented for
    H100-class GPUs (~18 GB talker + ~8 GB codec); on 16-24 GB it needs
    flash-attn / SDPA + the staged codec and is NOT guaranteed to fit —
    see README. Requires the MOSS-TTS repo cloned and installed (README).

omni_proxy
    Forwards synthesis to an OpenAI-compatible MOSS serving endpoint
    (vLLM-Omni or SGLang-Omni), e.g. MOSS-TTS-Local-Transformer-v1.5 —
    the documented 16-24 GB, 31-language (incl. Hindi) path. Local-Transformer
    cloning requires the accurate reference transcript (OMNI_REF_TEXT).

mock
    Generates a short tone. For tests and local plumbing only.

All backends implement: synthesize(text, reference_audio_path, language) -> audio_bytes (wav)
"""

import logging
import math
import struct
import wave
import io
import os
from typing import Optional

from . import config

logger = logging.getLogger("moss_tts.engine")


def _tone_wav(seconds: float = 0.8, freq: float = 440.0, rate: int = 24000) -> bytes:
    frames = b"".join(
        struct.pack("<h", int(8000 * math.sin(2 * math.pi * freq * t / rate)))
        for t in range(int(rate * seconds))
    )
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(frames)
    return buf.getvalue()


class VoiceEngine:
    """Loads once, synthesizes many times. Construct at app startup."""

    def __init__(self) -> None:
        self.backend = config.TTS_ENGINE
        if self.backend == "transformers":
            self._load_transformers()
        elif self.backend == "omni_proxy":
            logger.info("engine=omni_proxy target=%s model=%s", config.OMNI_BASE_URL, config.OMNI_MODEL)
        elif self.backend == "mock":
            logger.info("engine=mock — generated tone, not a real voice")
        else:
            raise RuntimeError(f"Unknown TTS_ENGINE={self.backend!r} (expected transformers|omni_proxy|mock)")

    # ------------------------------------------------------------------
    def _load_transformers(self) -> None:
        """Verify the official MOSS-TTS-v1.5 quick-start path (HF card)."""
        import importlib.util

        import torch
        from transformers import AutoModel, AutoProcessor

        pretrained = config.TTS_MODEL_ID
        device = config.TTS_DEVICE
        dtype = {"bfloat16": torch.bfloat16, "float16": torch.float16, "float32": torch.float32}[config.TTS_DTYPE]

        torch.backends.cuda.enable_cudnn_sdp(False)
        torch.backends.cuda.enable_flash_sdp(True)
        torch.backends.cuda.enable_mem_efficient_sdp(True)
        torch.backends.cuda.enable_math_sdp(True)

        self.processor = AutoProcessor.from_pretrained(pretrained, trust_remote_code=True)

        attn = "eager"
        if device.startswith("cuda"):
            if importlib.util.find_spec("flash_attn") is not None and dtype in {torch.float16, torch.bfloat16}:
                if torch.cuda.get_device_capability()[0] >= 8:
                    attn = "flash_attention_2"
            if attn == "eager":
                attn = "sdpa"
        logger.info("engine=transformers model=%s attn=%s dtype=%s", pretrained, attn, config.TTS_DTYPE)

        self.model = AutoModel.from_pretrained(
            pretrained,
            trust_remote_code=True,
            attn_implementation=attn,
            torch_dtype=dtype,
        ).to(device)
        self.model.eval()
        self.processor.audio_tokenizer = self.processor.audio_tokenizer.to(device)
        self._device = device

    # ------------------------------------------------------------------
    def synthesize(self, text: str, reference_audio_path: str, language: Optional[str] = None) -> bytes:
        if self.backend == "mock":
            return _tone_wav()
        if self.backend == "omni_proxy":
            return self._synthesize_omni(text, reference_audio_path, language)
        return self._synthesize_transformers(text, reference_audio_path, language)

    # ------------------------------------------------------------------
    def _synthesize_transformers(self, text: str, reference_audio_path: str, language: Optional[str]) -> bytes:
        import torch
        import torchaudio

        kwargs = {"text": text, "reference": [reference_audio_path]}
        if language:
            kwargs["language"] = language
        conversation = [self.processor.build_user_message(**kwargs)]
        batch = self.processor([conversation], mode="generation")
        input_ids = batch["input_ids"].to(self._device)
        attention_mask = batch["attention_mask"].to(self._device)
        with torch.no_grad():
            outputs = self.model.generate(
                input_ids=input_ids,
                attention_mask=attention_mask,
                max_new_tokens=4096,
            )
        for message in self.processor.decode(outputs):
            audio = message.audio_codes_list[0]
            out_path = self._tmp_wav()
            torchaudio.save(out_path, audio.unsqueeze(0), self.processor.model_config.sampling_rate)
            with open(out_path, "rb") as handle:
                data = handle.read()
            os.unlink(out_path)
            return data
        raise RuntimeError("MOSS-TTS returned no audio message")

    def _tmp_wav(self) -> str:
        import tempfile

        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        return path

    # ------------------------------------------------------------------
    def _synthesize_omni(self, text: str, reference_audio_path: str, language: Optional[str]) -> bytes:
        import httpx

        payload = {
            "model": config.OMNI_MODEL,
            "input": text,
            "ref_audio": os.path.abspath(reference_audio_path),
            "response_format": "wav",
            "voice": "default",
        }
        if language:
            payload["language"] = language
        if config.OMNI_REF_TEXT:
            payload["ref_text"] = config.OMNI_REF_TEXT
        resp = httpx.post(
            f"{config.OMNI_BASE_URL}/v1/audio/speech",
            json=payload,
            timeout=config.OMNI_TIMEOUT,
        )
        resp.raise_for_status()
        return resp.content
