"""Storage abstraction for uploads and generated audio.

Backends (STORAGE_BACKEND):
  local  — files under AUDIO_STORAGE_DIR (default; keeps current behavior)
  azure  — Azure Blob Storage (AZURE_STORAGE_CONNECTION_STRING +
           AZURE_STORAGE_CONTAINER)

The interface is deliberately narrow: save / exists / read / read_stream /
write_text / read_text / delete. Callers never hold public blob URLs —
downloads stream through the authenticated API.
"""

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterator

from .. import config

logger = logging.getLogger("mendaly.storage")


class StorageBackend(ABC):
    @abstractmethod
    def save(self, key: str, data: bytes) -> str:
        ...

    @abstractmethod
    def exists(self, key: str) -> bool:
        ...

    @abstractmethod
    def read(self, key: str) -> bytes:
        ...

    @abstractmethod
    def iter_read(self, key: str, chunk_size: int = 65536) -> Iterator[bytes]:
        ...

    @abstractmethod
    def write_text(self, key: str, text: str) -> None:
        ...

    @abstractmethod
    def read_text(self, key: str) -> str | None:
        ...

    @abstractmethod
    def delete(self, key: str) -> bool:
        ...

    @abstractmethod
    def ping(self) -> str:
        """Lightweight health probe: 'ok' or 'degraded'. Never raises."""
        ...


class LocalDiskStorage(StorageBackend):
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        safe = Path(key)
        if safe.is_absolute() or ".." in safe.parts:
            raise ValueError(f"Unsafe storage key: {key!r}")
        return self.root / safe

    def save(self, key: str, data: bytes) -> str:
        dest = self._path(key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return key

    def exists(self, key: str) -> bool:
        return self._path(key).exists()

    def read(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def iter_read(self, key: str, chunk_size: int = 65536) -> Iterator[bytes]:
        with open(self._path(key), "rb") as handle:
            while chunk := handle.read(chunk_size):
                yield chunk

    def write_text(self, key: str, text: str) -> None:
        dest = self._path(key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")

    def read_text(self, key: str) -> str | None:
        path = self._path(key)
        return path.read_text(encoding="utf-8") if path.exists() else None

    def delete(self, key: str) -> bool:
        try:
            self._path(key).unlink(missing_ok=False)
            return True
        except FileNotFoundError:
            return False
        except OSError:
            logger.warning("Could not delete local storage key %s", key, exc_info=True)
            return False

    def ping(self) -> str:
        try:
            probe = self._path(".health_probe")
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return "ok"
        except OSError:
            logger.warning("Local storage health probe failed for %s", self.root, exc_info=True)
            return "degraded"


class AzureBlobStorage(StorageBackend):
    def __init__(self, connection_string: str, container: str):
        if not connection_string:
            raise RuntimeError(
                "AZURE_STORAGE_CONNECTION_STRING is not set (required for STORAGE_BACKEND=azure). "
                "See DEPLOY.md for how to create the storage account and container."
            )
        try:
            from azure.storage.blob import BlobServiceClient
        except ImportError as exc:
            raise RuntimeError("azure-storage-blob is required for STORAGE_BACKEND=azure (pip install azure-storage-blob)") from exc
        self._service = BlobServiceClient.from_connection_string(
            connection_string,
            connection_timeout=config.HEALTH_TIMEOUT,
            read_timeout=30,
        )
        self._container = self._service.get_container_client(container)

    def _blob(self, key: str):
        normalized = key.replace("\\", "/").lstrip("/")
        if ".." in normalized.split("/"):
            raise ValueError(f"Unsafe storage key: {key!r}")
        return self._container.get_blob_client(normalized)

    def save(self, key: str, data: bytes) -> str:
        normalized = key.replace("\\", "/").lstrip("/")
        self._blob(normalized).upload_blob(data, overwrite=True)
        return normalized

    def exists(self, key: str) -> bool:
        try:
            return bool(self._blob(key).exists())
        except Exception:
            logger.warning("Azure blob exists() failed for key %s", key, exc_info=True)
            return False

    def read(self, key: str) -> bytes:
        try:
            return self._blob(key).download_blob().readall()
        except Exception as exc:
            from azure.core.exceptions import ResourceNotFoundError

            if isinstance(exc, ResourceNotFoundError):
                raise FileNotFoundError(f"Blob not found: {key}") from exc
            raise

    def iter_read(self, key: str, chunk_size: int = 65536) -> Iterator[bytes]:
        from azure.core.exceptions import ResourceNotFoundError

        try:
            downloader = self._blob(key).download_blob()
            for chunk in downloader.chunks(chunk_size=chunk_size):
                yield chunk
        except ResourceNotFoundError as exc:
            raise FileNotFoundError(f"Blob not found: {key}") from exc

    def write_text(self, key: str, text: str) -> None:
        self.save(key, text.encode("utf-8"))

    def read_text(self, key: str) -> str | None:
        try:
            return self.read(key).decode("utf-8")
        except FileNotFoundError:
            return None

    def delete(self, key: str) -> bool:
        from azure.core.exceptions import ResourceNotFoundError

        try:
            self._blob(key).delete_blob()
            return True
        except ResourceNotFoundError:
            return False
        except Exception:
            logger.warning("Azure blob delete failed for key %s", key, exc_info=True)
            return False

    def ping(self) -> str:
        try:
            return "ok" if self._container.exists(timeout=config.HEALTH_TIMEOUT) else "degraded"
        except Exception:
            logger.warning("Azure container health probe failed for %s", self._container.container_name, exc_info=True)
            return "degraded"


_storage = None


def get_storage() -> StorageBackend:
    global _storage
    if _storage is not None:
        return _storage
    if config.STORAGE_BACKEND == "local":
        _storage = LocalDiskStorage(config.AUDIO_STORAGE_DIR)
    elif config.STORAGE_BACKEND == "azure":
        _storage = AzureBlobStorage(config.AZURE_STORAGE_CONNECTION_STRING, config.AZURE_STORAGE_CONTAINER)
    else:
        raise RuntimeError(f"Unknown STORAGE_BACKEND={config.STORAGE_BACKEND!r}")
    return _storage


def delete_uri(uri: str | None) -> None:
    """Delete a stored upload/audio blob: local file if it exists, else a storage key."""
    if not uri:
        return
    try:
        import os
        if os.path.exists(uri):
            Path(uri).unlink(missing_ok=True)
            return
        get_storage().delete(uri)
    except Exception:
        logger.warning("Could not delete stored file %s", uri, exc_info=True)


def reset_storage_for_tests() -> None:
    global _storage
    _storage = None
