"""Fill the area behind detected parts so moving a part reveals plausible background."""

from __future__ import annotations

import cv2
import numpy as np

from app.pipeline.segmentation import Part


def inpaint_background(image: np.ndarray, parts: list[Part], work_side: int = 480) -> np.ndarray:
    h, w = image.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    for p in parts:
        mask = np.maximum(mask, p.mask)
    if not mask.any():
        return image.copy()

    if mask.mean() / 255.0 > 0.6:
        # Part covers (nearly) everything: nothing to inpaint from, use a soft blur instead.
        return cv2.GaussianBlur(image, (0, 0), max(h, w) / 40)

    # Segmentation runs at low resolution and can clip thin tips; grow the hole to cover them.
    grow = max(3, (max(h, w) // 60) | 1)
    mask = np.asarray(
        cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow, grow))), dtype=np.uint8
    )

    scale = min(1.0, work_side / max(h, w))
    sw, sh = max(1, round(w * scale)), max(1, round(h * scale))
    small = cv2.resize(image, (sw, sh), interpolation=cv2.INTER_AREA)
    msmall = cv2.resize(mask, (sw, sh), interpolation=cv2.INTER_NEAREST)
    # Grow the hole slightly so part edge pixels are not used as source colour.
    msmall = cv2.dilate(msmall, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    filled = cv2.inpaint(small, msmall, 5, cv2.INPAINT_TELEA)
    filled = cv2.resize(filled, (w, h), interpolation=cv2.INTER_CUBIC)

    hole = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    out = image.copy()
    out[hole > 0] = filled[hole > 0]
    return out
