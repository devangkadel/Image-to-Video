"""Light part detection with OpenCV only, behind a pluggable Segmenter interface."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import cv2
import numpy as np


@dataclass
class Part:
    mask: np.ndarray  # uint8 (H, W), 0 or 255, full image resolution
    bbox: tuple[int, int, int, int]  # x, y, w, h
    area: int


class Segmenter(Protocol):
    def segment(self, image: np.ndarray) -> list[Part]: ...


def whole_image_part(image: np.ndarray) -> Part:
    h, w = image.shape[:2]
    return Part(np.full((h, w), 255, np.uint8), (0, 0, w, h), h * w)


class OpenCVSegmenter:
    """Estimate the background colour from the image border, treat pixels far from it as
    foreground, and split the foreground into connected components."""

    def __init__(
        self, max_parts: int = 5, min_area_frac: float = 0.005, work_side: int = 320
    ) -> None:
        self.max_parts = max_parts
        self.min_area_frac = min_area_frac
        self.work_side = work_side

    def segment(self, image: np.ndarray) -> list[Part]:
        h, w = image.shape[:2]
        scale = min(1.0, self.work_side / max(h, w))
        small = cv2.resize(
            image,
            (max(1, round(w * scale)), max(1, round(h * scale))),
            interpolation=cv2.INTER_AREA,
        )
        sh, sw = small.shape[:2]
        lab = cv2.cvtColor(cv2.GaussianBlur(small, (5, 5), 0), cv2.COLOR_RGB2LAB).astype(np.float32)

        b = max(2, min(sh, sw) // 20)
        border = np.concatenate(
            [
                lab[:b].reshape(-1, 3),
                lab[-b:].reshape(-1, 3),
                lab[:, :b].reshape(-1, 3),
                lab[:, -b:].reshape(-1, 3),
            ]
        )
        bg_color = np.median(border, axis=0)
        dist = np.linalg.norm(lab - bg_color, axis=2)
        dist8 = np.clip(dist * 255.0 / max(dist.max(), 1.0), 0, 255).astype(np.uint8)
        thresh, binary = cv2.threshold(dist8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        # Reject near-uniform images where Otsu would just split noise.
        if dist.max() < 18 or thresh < 8:
            return [whole_image_part(image)]

        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, k)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, k)

        n, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
        min_area = self.min_area_frac * sh * sw
        comps = [
            (int(stats[i, cv2.CC_STAT_AREA]), i)
            for i in range(1, n)
            if stats[i, cv2.CC_STAT_AREA] >= min_area
        ]
        comps.sort(reverse=True)
        comps = comps[: self.max_parts]
        if not comps or sum(a for a, _ in comps) > 0.9 * sh * sw:
            return [whole_image_part(image)]

        parts: list[Part] = []
        for _, i in comps:
            m_small = (labels == i).astype(np.uint8) * 255
            m = cv2.resize(m_small, (w, h), interpolation=cv2.INTER_LINEAR)
            m = (m > 127).astype(np.uint8) * 255
            ys, xs = np.nonzero(m)
            if len(xs) == 0:
                continue
            x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
            parts.append(Part(m, (x0, y0, x1 - x0 + 1, y1 - y0 + 1), int(len(xs))))
        return parts or [whole_image_part(image)]
