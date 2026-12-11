"""Validate (magic bytes) and normalize uploaded images."""

from __future__ import annotations

import io
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIDE = 1920
MAX_PIXELS = 50_000_000
MIN_SIDE = 32


class ImageValidationError(ValueError):
    def __init__(self, message: str, status: int = 415) -> None:
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class ImageKind:
    ext: str
    mime: str


def sniff(data: bytes) -> ImageKind | None:
    """Detect JPEG/PNG/WebP from magic bytes only."""
    if data.startswith(b"\xff\xd8\xff"):
        return ImageKind("jpg", "image/jpeg")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ImageKind("png", "image/png")
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ImageKind("webp", "image/webp")
    return None


def validate_upload(data: bytes, max_bytes: int) -> ImageKind:
    if len(data) > max_bytes:
        raise ImageValidationError("file too large", status=413)
    kind = sniff(data)
    if kind is None:
        raise ImageValidationError("unsupported file type (JPEG, PNG or WebP required)")
    return kind


def load_normalized(data: bytes) -> np.ndarray:
    """Decode, apply EXIF orientation, convert to RGB uint8, cap the longest side."""
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.width * probe.height > MAX_PIXELS:
                raise ImageValidationError("image dimensions too large", status=413)
        img: Image.Image = Image.open(io.BytesIO(data))
        img = ImageOps.exif_transpose(img) or img
        if img.mode in ("RGBA", "LA", "P"):
            rgba = img.convert("RGBA")
            bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
            img = Image.alpha_composite(bg, rgba)
        img = img.convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise ImageValidationError("corrupt or unreadable image", status=400) from exc
    if min(img.size) < MIN_SIDE:
        raise ImageValidationError("image too small", status=400)
    scale = MAX_SIDE / max(img.size)
    if scale < 1:
        img = img.resize(
            (round(img.width * scale), round(img.height * scale)), Image.Resampling.LANCZOS
        )
    return np.asarray(img, dtype=np.uint8).copy()
