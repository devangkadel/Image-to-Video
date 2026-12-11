import io

import cv2
import numpy as np
import pytest
from PIL import Image

BG = (235, 235, 225)


def make_shapes_array(w: int = 640, h: int = 480, flip: bool = False) -> np.ndarray:
    """Light background with three distinct shapes: red circle, blue square, green triangle."""
    img = np.full((h, w, 3), BG, np.uint8)
    cv2.circle(img, (130, 130), 70, (220, 30, 30), -1)
    cv2.rectangle(img, (400, 70), (540, 210), (30, 60, 220), -1)
    cv2.fillPoly(img, [np.array([[320, 420], [220, 290], [420, 290]])], (30, 180, 60))
    return img[:, ::-1].copy() if flip else img


def to_bytes(arr: np.ndarray, fmt: str = "PNG") -> bytes:
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, fmt)
    return buf.getvalue()


@pytest.fixture
def shapes() -> np.ndarray:
    return make_shapes_array()


@pytest.fixture
def shapes_png() -> bytes:
    return to_bytes(make_shapes_array())
