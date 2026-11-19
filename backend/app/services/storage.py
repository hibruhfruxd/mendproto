"""Storage abstraction for generated audio (and other binary blobs).

Only the local-disk backend exists today; the interface is deliberately
narrow so Azure Blob Storage can be dropped in later (STORAGE_BACKEND=azure)
without touching call sites.
"""

import logging
from abc import ABC, abstractmethod
from pathlib import Path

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
    def write_text(self, key: str, text: str) -> None:
        ...

    @abstractmethod
    def read_text(self, key: str) -> str | None:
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

    def write_text(self, key: str, text: str) -> None:
        dest = self._path(key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")

    def read_text(self, key: str) -> str | None:
        path = self._path(key)
        return path.read_text(encoding="utf-8") if path.exists() else None


_storage = None


def get_storage() -> StorageBackend:
    global _storage
    if _storage is not None:
        return _storage
    if config.STORAGE_BACKEND == "local":
        _storage = LocalDiskStorage(config.AUDIO_STORAGE_DIR)
    else:
        raise RuntimeError(f"Unknown STORAGE_BACKEND={config.STORAGE_BACKEND!r}")
    return _storage


def reset_storage_for_tests() -> None:
    global _storage
    _storage = None
