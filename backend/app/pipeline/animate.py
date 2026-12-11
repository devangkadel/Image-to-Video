"""Per-part animation (drift, zoom, rotation) over an inpainted background."""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass

import cv2
import numpy as np

from app.pipeline.segmentation import Part


def ease(t: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * t)


@dataclass
class Motion:
    dx: float
    dy: float
    scale: float
    angle: float  # degrees


def part_motion(index: int, scene_index: int, t: float, width: int) -> Motion:
    """Deterministic, distinct motion per part. t in [0, 1]."""
    e = ease(t)
    theta = math.radians((index * 137.5 + scene_index * 53.0) % 360)
    amp = (0.03 + 0.012 * (index % 3)) * width
    zoom = 0.07 if index % 2 == 0 else -0.05
    rot = 2.5 if (index + scene_index) % 2 == 0 else -2.5
    return Motion(math.cos(theta) * amp * e, math.sin(theta) * amp * e, 1 + zoom * e, rot * e)


@dataclass
class Layer:
    premult: np.ndarray  # float32 (h, w, 3) premultiplied RGB
    alpha: np.ndarray  # float32 (h, w) 0..1
    x: float  # top-left on canvas
    y: float


def fit_to_canvas(image: np.ndarray, width: int, height: int) -> tuple[np.ndarray, float, int, int]:
    """Letterbox `image` over a blurred cover of itself: canvas, scale, offset x, offset y."""
    h, w = image.shape[:2]
    s = min(width / w, height / h)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    fitted = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    if nw == width and nh == height:
        return fitted, s, 0, 0
    cover_s = max(width / w, height / h)
    cover = cv2.resize(
        image,
        (max(width, round(w * cover_s)), max(height, round(h * cover_s))),
        interpolation=cv2.INTER_AREA,
    )
    cy, cx = (cover.shape[0] - height) // 2, (cover.shape[1] - width) // 2
    canvas = cv2.GaussianBlur(
        cover[cy : cy + height, cx : cx + width], (0, 0), max(width, height) / 50
    )
    ox, oy = (width - nw) // 2, (height - nh) // 2
    canvas[oy : oy + nh, ox : ox + nw] = fitted
    return canvas, s, ox, oy


class Scene:
    """One image rendered at one canvas size. Frames are produced lazily."""

    def __init__(
        self,
        image: np.ndarray,
        parts: list[Part],
        background: np.ndarray,
        width: int,
        height: int,
        scene_index: int = 0,
    ) -> None:
        self.width, self.height, self.scene_index = width, height, scene_index
        self.bg, s, ox, oy = fit_to_canvas(background, width, height)
        self.layers: list[Layer] = []
        for p in parts:
            x, y, w, h = p.bbox
            pad = 2
            x0, y0 = max(0, x - pad), max(0, y - pad)
            x1, y1 = min(image.shape[1], x + w + pad), min(image.shape[0], y + h + pad)
            crop = image[y0:y1, x0:x1]
            m = p.mask[y0:y1, x0:x1]
            nw, nh = max(1, round((x1 - x0) * s)), max(1, round((y1 - y0) * s))
            crop = cv2.resize(
                crop, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC
            )
            m = cv2.resize(m, (nw, nh), interpolation=cv2.INTER_LINEAR)
            m = cv2.GaussianBlur(m, (0, 0), 1.0)
            alpha = m.astype(np.float32) / 255.0
            premult = crop.astype(np.float32) * alpha[..., None]
            self.layers.append(Layer(premult, alpha, x0 * s + ox, y0 * s + oy))

    def render(self, t: float) -> np.ndarray:
        W, H = self.width, self.height
        e = ease(t)
        # Background: slow zoom + gentle pan (always >= 1 so no empty borders).
        bs = 1.0 + 0.05 * e
        M = np.array(
            [[bs, 0, (1 - bs) * W / 2 - 0.01 * W * e], [0, bs, (1 - bs) * H / 2]], np.float32
        )
        frame = cv2.warpAffine(
            self.bg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
        )
        frame_f = frame.astype(np.float32)
        for i, layer in enumerate(self.layers):
            self._blit(frame_f, layer, part_motion(i, self.scene_index, t, W))
        return np.clip(frame_f, 0, 255).astype(np.uint8)

    def _blit(self, frame: np.ndarray, layer: Layer, mo: Motion) -> None:
        H, W = frame.shape[:2]
        h, w = layer.alpha.shape
        cx, cy = w / 2, h / 2
        R = cv2.getRotationMatrix2D((cx, cy), mo.angle, mo.scale)  # maps crop -> crop-space
        R[0, 2] += layer.x + mo.dx
        R[1, 2] += layer.y + mo.dy
        corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ R.T
        rx0 = max(0, int(math.floor(corners[:, 0].min())))
        ry0 = max(0, int(math.floor(corners[:, 1].min())))
        rx1 = min(W, int(math.ceil(corners[:, 0].max())))
        ry1 = min(H, int(math.ceil(corners[:, 1].max())))
        if rx1 <= rx0 or ry1 <= ry0:
            return
        R[0, 2] -= rx0
        R[1, 2] -= ry0
        packed = np.dstack([layer.premult, layer.alpha])  # 4 channels
        warped = cv2.warpAffine(
            packed,
            R,
            (rx1 - rx0, ry1 - ry0),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0,
        )
        roi = frame[ry0:ry1, rx0:rx1]
        roi *= 1.0 - warped[..., 3:4]
        roi += warped[..., :3]

    def frames(self, count: int) -> Iterator[np.ndarray]:
        for k in range(count):
            yield self.render(k / max(1, count - 1))
