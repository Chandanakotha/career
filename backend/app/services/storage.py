"""Storage abstraction for resume files.

The rest of the application talks to an abstract ``StorageBackend`` and never
touches the filesystem directly.  For development we use ``LocalStorageBackend``
(files under ``backend/uploads/resumes``).  A ``SupabaseStorageBackend`` can be
dropped in later by implementing the same interface and flipping
``settings.STORAGE_BACKEND`` — no changes are required in the service, repository
or route layers.

The value persisted in ``Resume.file_path`` is a backend-relative *storage key*
(e.g. ``resumes/12/ab12cd34.pdf``), never an absolute path.  This keeps the
database portable across storage backends.
"""

from __future__ import annotations

import os
import shutil
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from app.core.config import settings


class StorageError(Exception):
    """Raised when a storage operation fails."""


class StorageBackend(ABC):
    """Abstract interface every storage backend must implement."""

    @abstractmethod
    def build_key(self, user_id: int, extension: str) -> str:
        """Return a new unique storage key for a user's file."""

    @abstractmethod
    def save(self, key: str, data: bytes) -> None:
        """Persist ``data`` under ``key``, overwriting if it already exists."""

    @abstractmethod
    def read(self, key: str) -> bytes:
        """Return the bytes stored under ``key``. Raises ``StorageError`` if missing."""

    @abstractmethod
    def delete(self, key: str) -> None:
        """Remove the object at ``key``. Missing objects are ignored."""

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Return True if an object exists at ``key``."""


class LocalStorageBackend(StorageBackend):
    """Stores files on the local filesystem under ``settings.UPLOAD_DIR``."""

    def __init__(self, base_dir: str | None = None, subdir: str | None = None) -> None:
        self.base_dir = Path(base_dir or settings.UPLOAD_DIR)
        self.subdir = subdir or settings.RESUME_SUBDIR

    def _abs_path(self, key: str) -> Path:
        # ``key`` is always relative; block traversal outside the base directory.
        candidate = (self.base_dir / key).resolve()
        base = self.base_dir.resolve()
        if base not in candidate.parents and candidate != base:
            raise StorageError("Resolved storage path escapes the upload directory.")
        return candidate

    def build_key(self, user_id: int, extension: str) -> str:
        ext = extension.lower().lstrip(".")
        return f"{self.subdir}/{user_id}/{uuid.uuid4().hex}.{ext}"

    def save(self, key: str, data: bytes) -> None:
        path = self._abs_path(key)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
        except OSError as exc:  # pragma: no cover - filesystem failure
            raise StorageError(f"Failed to write file: {exc}") from exc

    def read(self, key: str) -> bytes:
        path = self._abs_path(key)
        if not path.exists():
            raise StorageError("File not found in storage.")
        try:
            with open(path, "rb") as f:
                return f.read()
        except OSError as exc:  # pragma: no cover - filesystem failure
            raise StorageError(f"Failed to read file: {exc}") from exc

    def delete(self, key: str) -> None:
        path = self._abs_path(key)
        try:
            if path.exists():
                os.remove(path)
        except OSError as exc:  # pragma: no cover - filesystem failure
            raise StorageError(f"Failed to delete file: {exc}") from exc

    def exists(self, key: str) -> bool:
        return self._abs_path(key).exists()


# Content types for the resume file formats the app accepts. Object storage keeps
# whatever is set at upload time and serves it back on download; a wrong or absent
# type makes a browser download the file as octet-stream instead of previewing it.
_CONTENT_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "doc": "application/msword",
}


class SupabaseStorageBackend(StorageBackend):
    """Stores files in a private Supabase Storage bucket.

    Uploads survive redeploys, unlike ``LocalStorageBackend`` on an ephemeral
    container disk. Authenticated with the *service-role* key, which bypasses row
    level security — it must stay server-side and never reach the frontend.

    The object path is a backend-relative key (``{user_id}/{uuid}.pdf``); the
    bucket itself is the namespace, so there is no ``resumes/`` prefix as in the
    local backend. Keys are only ever meaningful to the backend that minted them,
    which is why ``Resume.file_path`` stays portable (see the module docstring).
    """

    def __init__(self, subdir: str | None = None) -> None:
        # Import lazily: the ``supabase`` package is only a dependency of the
        # production storage path, so local development and the test suite (which
        # run STORAGE_BACKEND=local) never need it installed to import this module.
        try:
            from supabase import create_client
        except ImportError as exc:  # pragma: no cover - depends on optional dep
            raise StorageError(
                "STORAGE_BACKEND=supabase requires the 'supabase' package. "
                "Install it with: pip install -r requirements.txt"
            ) from exc

        url = settings.SUPABASE_URL.strip()
        service_key = settings.SUPABASE_SERVICE_ROLE_KEY.strip()
        if not url or not service_key:
            raise StorageError(
                "STORAGE_BACKEND=supabase requires SUPABASE_URL and "
                "SUPABASE_SERVICE_ROLE_KEY to be set."
            )

        self.subdir = subdir or settings.RESUME_SUBDIR
        self.bucket_name = settings.SUPABASE_STORAGE_BUCKET
        self._client = create_client(url, service_key)

    @property
    def _bucket(self):
        return self._client.storage.from_(self.bucket_name)

    def build_key(self, user_id: int, extension: str) -> str:
        ext = extension.lower().lstrip(".")
        return f"{self.subdir}/{user_id}/{uuid.uuid4().hex}.{ext}"

    def save(self, key: str, data: bytes) -> None:
        ext = key.rsplit(".", 1)[-1].lower()
        content_type = _CONTENT_TYPES.get(ext, "application/octet-stream")
        try:
            self._bucket.upload(
                path=key,
                file=data,
                # Values must be strings: they become HTTP headers on the request.
                # upsert=true so re-saving the same key overwrites, per the contract.
                file_options={"content-type": content_type, "upsert": "true"},
            )
        except Exception as exc:  # noqa: BLE001 - client raises provider-specific types
            raise StorageError(f"Failed to upload file to Supabase: {exc}") from exc

    def read(self, key: str) -> bytes:
        try:
            return self._bucket.download(key)
        except Exception as exc:  # noqa: BLE001 - missing object raises a client error
            # Mirrors LocalStorageBackend: any read failure (missing or otherwise)
            # surfaces as StorageError, which resume_service maps to a 404.
            raise StorageError(f"File not found in storage: {exc}") from exc

    def delete(self, key: str) -> None:
        try:
            self._bucket.remove([key])
        except Exception as exc:  # noqa: BLE001 - removing a missing key is a no-op
            raise StorageError(f"Failed to delete file from Supabase: {exc}") from exc

    def exists(self, key: str) -> bool:
        # Storage has no direct stat; list the parent folder and match the name.
        folder, _, name = key.rpartition("/")
        try:
            entries = self._bucket.list(folder)
        except Exception:  # noqa: BLE001 - treat an unlistable folder as absent
            return False
        return any(entry.get("name") == name for entry in entries)


_backend: StorageBackend | None = None


def get_storage() -> StorageBackend:
    """Return the process-wide storage backend selected by configuration."""
    global _backend
    if _backend is None:
        if settings.STORAGE_BACKEND == "supabase":
            _backend = SupabaseStorageBackend()
        else:
            _backend = LocalStorageBackend()
    return _backend
