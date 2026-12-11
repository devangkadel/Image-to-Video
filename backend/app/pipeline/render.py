"""Orchestrates the whole pipeline. No HTTP or DB knowledge."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.config import QUALITIES
from app.pipeline.animate import Scene
from app.pipeline.compose import crossfade_scenes, total_frames
from app.pipeline.encoder import VideoFormat, encode_frames
from app.pipeline.images import load_normalized
from app.pipeline.inpaint import inpaint_background
from app.pipeline.segmentation import OpenCVSegmenter, Part, Segmenter
from app.pipeline.thumbnail import save_thumbnail

ProgressCb = Callable[[int], None]
OutputPath = Callable[[str], Path]


@dataclass
class RenderResult:
    qualities: list[str]
    duration_s: float
    part_counts: list[int]


@dataclass
class Prepared:
    image: np.ndarray
    parts: list[Part]
    background: np.ndarray


def prepare_images(images: list[np.ndarray], segmenter: Segmenter) -> list[Prepared]:
    out = []
    for img in images:
        parts = segmenter.segment(img)
        out.append(Prepared(img, parts, inpaint_background(img, parts)))
    return out


def render_video(
    image_paths: list[Path],
    video_path_for: OutputPath,
    thumb_path: Path,
    fmt: VideoFormat,
    fps: int = 24,
    scene_seconds: float = 3.0,
    fade_seconds: float = 0.5,
    qualities: dict[str, tuple[int, int]] | None = None,
    segmenter: Segmenter | None = None,
    progress: ProgressCb | None = None,
) -> RenderResult:
    qualities = qualities or QUALITIES
    segmenter = segmenter or OpenCVSegmenter()
    report = progress or (lambda _p: None)

    images = [load_normalized(p.read_bytes()) for p in image_paths]
    prepared: list[Prepared] = []
    for i, img in enumerate(images):
        prepared.extend(prepare_images([img], segmenter))
        report(round(10 * (i + 1) / len(images)))

    scene_frames = round(scene_seconds * fps)
    fade_frames = round(fade_seconds * fps)
    n = total_frames(len(prepared), scene_frames, fade_frames)
    grand_total = n * len(qualities)
    done = 0

    for qi, (quality, (w, h)) in enumerate(qualities.items()):
        scenes = [
            Scene(p.image, p.parts, p.background, w, h, scene_index=si)
            for si, p in enumerate(prepared)
        ]

        def counted(frames_iter: Iterator[np.ndarray], first_quality: bool) -> Iterator[np.ndarray]:
            nonlocal done
            first = True
            for fr in frames_iter:
                if first and first_quality:
                    save_thumbnail(fr, thumb_path)
                first = False
                done += 1
                if done % 6 == 0:
                    report(10 + round(89 * done / grand_total))
                yield fr

        encode_frames(
            counted(crossfade_scenes(scenes, scene_frames, fade_frames), qi == 0),
            video_path_for(quality),
            w,
            h,
            fps,
            fmt,
        )

    report(100)
    return RenderResult(list(qualities), n / fps, [len(p.parts) for p in prepared])
