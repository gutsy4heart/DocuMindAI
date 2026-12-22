import uuid
from pathlib import Path
from typing import BinaryIO, Protocol

from django.conf import settings


class ObjectStore(Protocol):
    def put(self, data: bytes, suffix: str) -> str: ...
    def open(self, key: str) -> BinaryIO: ...
    def read(self, key: str) -> bytes: ...
    def delete(self, key: str) -> None: ...


class LocalObjectStore:
    def path(self, key: str) -> Path:
        if Path(key).name != key or not key or key.startswith(".") or "/" in key or "\\" in key:
            raise ValueError("Invalid storage key")
        return Path(settings.MEDIA_ROOT) / key

    def put(self, data: bytes, suffix: str) -> str:
        key = f"{uuid.uuid4().hex}.{suffix}"
        path = self.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
        return key

    def open(self, key: str) -> BinaryIO:
        return self.path(key).open("rb")

    def read(self, key: str) -> bytes:
        with self.open(key) as stream:
            return stream.read()

    def delete(self, key: str) -> None:
        self.path(key).unlink(missing_ok=True)


def object_store() -> ObjectStore:
    return LocalObjectStore()
