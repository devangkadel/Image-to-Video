import re
import shutil
from pathlib import Path

from app.config import QUALITIES

_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_EXT_RE = re.compile(r"^[a-z0-9]{2,5}$")


class StorageError(ValueError):
    pass


class LocalStorage:
    """Filesystem storage. Every path is built from validated parts and checked to stay in root."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        (self.root / "uploads").mkdir(parents=True, exist_ok=True)
        (self.root / "videos").mkdir(parents=True, exist_ok=True)

    def _dir(self, kind: str, video_id: str) -> Path:
        if not _ID_RE.match(video_id):
            raise StorageError("invalid id")
        path = (self.root / kind / video_id).resolve()
        if not path.is_relative_to(self.root / kind):
            raise StorageError("path escapes storage root")
        return path

    def save_upload(self, video_id: str, index: int, ext: str, data: bytes) -> Path:
        if not _EXT_RE.match(ext):
            raise StorageError("invalid extension")
        d = self._dir("uploads", video_id)
        d.mkdir(parents=True, exist_ok=True)
        path = d / f"{index:02d}.{ext}"
        path.write_bytes(data)
        return path

    def list_uploads(self, video_id: str) -> list[Path]:
        d = self._dir("uploads", video_id)
        return sorted(d.iterdir()) if d.exists() else []

    def video_path(self, video_id: str, quality: str, ext: str) -> Path:
        if quality not in QUALITIES:
            raise StorageError("invalid quality")
        if not _EXT_RE.match(ext):
            raise StorageError("invalid extension")
        d = self._dir("videos", video_id)
        d.mkdir(parents=True, exist_ok=True)
        return d / f"{quality}.{ext}"

    def thumb_path(self, video_id: str) -> Path:
        d = self._dir("videos", video_id)
        d.mkdir(parents=True, exist_ok=True)
        return d / "thumb.jpg"

    def delete_video(self, video_id: str) -> None:
        for kind in ("uploads", "videos"):
            shutil.rmtree(self._dir(kind, video_id), ignore_errors=True)
