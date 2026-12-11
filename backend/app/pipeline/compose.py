"""Concatenate scenes with cross-fades, lazily."""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np

from app.pipeline.animate import Scene


def total_frames(n_scenes: int, scene_frames: int, fade_frames: int) -> int:
    return n_scenes * scene_frames - max(0, n_scenes - 1) * fade_frames


def blend(a: np.ndarray, b: np.ndarray, alpha: float) -> np.ndarray:
    return ((1.0 - alpha) * a.astype(np.float32) + alpha * b.astype(np.float32)).astype(np.uint8)


def crossfade_scenes(
    scenes: list[Scene], scene_frames: int, fade_frames: int
) -> Iterator[np.ndarray]:
    if scene_frames <= 2 * fade_frames:
        raise ValueError("scene must be longer than two fades")
    tail: list[np.ndarray] = []
    for i, scene in enumerate(scenes):
        it = scene.frames(scene_frames)
        if i > 0:
            for j in range(fade_frames):
                yield blend(tail[j], next(it), (j + 1) / (fade_frames + 1))
        last = i == len(scenes) - 1
        body = scene_frames - (0 if i == 0 else fade_frames) - (0 if last else fade_frames)
        for _ in range(body):
            yield next(it)
        tail = [] if last else [next(it) for _ in range(fade_frames)]
