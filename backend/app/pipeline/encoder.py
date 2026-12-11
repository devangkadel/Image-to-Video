"""Silent video encoding with PyAV only. Never OpenCV VideoWriter, never a media-tool subprocess."""

from __future__ import annotations

import functools
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import av
import numpy as np


@dataclass(frozen=True)
class VideoFormat:
    encoder: str  # PyAV encoder name, e.g. libx264
    codec: str  # reported codec, e.g. h264
    container: str  # PyAV/ffmpeg muxer, e.g. mp4
    extension: str
    mime_type: str
    codec_options: dict[str, str] = field(default_factory=dict)
    container_options: dict[str, str] = field(default_factory=dict)


H264_MP4 = VideoFormat(
    encoder="libx264",
    codec="h264",
    container="mp4",
    extension="mp4",
    mime_type="video/mp4",
    codec_options={"preset": "veryfast", "crf": "23"},
    container_options={"movflags": "+faststart"},
)
VP9_WEBM = VideoFormat(
    encoder="libvpx-vp9",
    codec="vp9",
    container="webm",
    extension="webm",
    mime_type="video/webm",
    codec_options={"crf": "32", "b": "0", "deadline": "realtime", "cpu-used": "8"},
)


def _probe(fmt: VideoFormat) -> bool:
    """Really encode two tiny frames into a temp file (faststart needs a real file)."""
    import tempfile

    try:
        with tempfile.TemporaryDirectory() as tmp:
            return _probe_into(fmt, Path(tmp) / f"probe.{fmt.extension}")
    except Exception:
        return False


def _probe_into(fmt: VideoFormat, path: Path) -> bool:
    try:
        container = av.open(
            str(path), mode="w", format=fmt.container, options=fmt.container_options
        )
        stream: Any = container.add_stream(fmt.encoder, rate=24, options=fmt.codec_options)
        stream.width, stream.height, stream.pix_fmt = 64, 64, "yuv420p"
        arr = np.zeros((64, 64, 3), dtype=np.uint8)
        for _ in range(2):
            frame = av.VideoFrame.from_ndarray(arr, format="rgb24").reformat(format="yuv420p")
            for pkt in stream.encode(frame):
                container.mux(pkt)
        for pkt in stream.encode():
            container.mux(pkt)
        container.close()
        return True
    except Exception:
        return False


@functools.lru_cache(maxsize=1)
def _select(force_webm: bool) -> VideoFormat:
    if not force_webm and _probe(H264_MP4):
        return H264_MP4
    if _probe(VP9_WEBM):
        return VP9_WEBM
    raise RuntimeError("Neither H.264 nor VP9 encoder is available in this PyAV build")


def select_format(force_webm: bool = False) -> VideoFormat:
    """Prefer H.264/MP4; fall back to VP9/WebM. Result is cached."""
    return _select(force_webm)


def encode_frames(
    frames: Iterable[np.ndarray],
    path: Path,
    width: int,
    height: int,
    fps: int,
    fmt: VideoFormat,
) -> int:
    """Encode RGB uint8 frames (H, W, 3) to `path`. Returns frame count."""
    if width % 2 or height % 2:
        raise ValueError("width and height must be even for yuv420p")
    container = av.open(str(path), mode="w", format=fmt.container, options=fmt.container_options)
    try:
        stream: Any = container.add_stream(fmt.encoder, rate=fps, options=fmt.codec_options)
        stream.width, stream.height, stream.pix_fmt = width, height, "yuv420p"
        count = 0
        for arr in frames:
            frame = av.VideoFrame.from_ndarray(np.ascontiguousarray(arr), format="rgb24")
            for pkt in stream.encode(frame.reformat(format="yuv420p")):
                container.mux(pkt)
            count += 1
        for pkt in stream.encode():
            container.mux(pkt)
        return count
    finally:
        container.close()
