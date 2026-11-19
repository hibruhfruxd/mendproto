"""Judge cloned voices by ear on a rented GPU.

Usage (on the VM, MOSS-TTS installed per README):

    python scripts/tts_eval.py --reference path/to/reference.wav \
        --out eval_out [--language Hindi] [--engine transformers]

Writes one WAV per sentence (en, hi, hinglish) into --out.
Set TTS_ENGINE=mock to smoke-test without a GPU (output is a tone).
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.engine import VoiceEngine  # noqa: E402

SENTENCES = [
    ("en_1", "English", "Hello, it's me. I'm so glad we could talk today."),
    ("en_2", "English", "Remember, take your medicine after dinner, beta."),
    ("en_3", "English", "The garden is doing well. The tomatoes are almost ready."),
    ("hi_1", "Hindi", "नमस्ते, मैं आपसे बात करके बहुत खुश हूँ।"),
    ("hi_2", "Hindi", "बेटा, रात को देर मत किया करो।"),
    ("hi_3", "Hindi", "বাগান की टमाटरें अब तैयार हो रही हैं।"),
    ("hinglish_1", "Hindi", "Beta, chai ban gayi hai, aajao jaldi."),
    ("hinglish_2", "Hindi", "Kal office mein meeting hai, subah uthna theek se."),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="MOSS-TTS voice-clone evaluation harness")
    parser.add_argument("--reference", required=True, help="Reference audio clip of the target voice")
    parser.add_argument("--out", default="eval_out", help="Output directory")
    parser.add_argument("--language", default=None, help="Override language tag for ALL sentences (e.g. Hindi, English)")
    args = parser.parse_args()

    engine = VoiceEngine()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    for sentence_id, language, text in SENTENCES:
        tag = args.language or language
        print(f"[{sentence_id}] language={tag} :: {text}")
        audio = engine.synthesize(text=text, reference_audio_path=args.reference, language=tag)
        dest = out_dir / f"{sentence_id}.wav"
        dest.write_bytes(audio)
        print(f"        -> {dest} ({len(audio)} bytes)")

    print("Done. Listen to the files in", out_dir)


if __name__ == "__main__":
    main()
