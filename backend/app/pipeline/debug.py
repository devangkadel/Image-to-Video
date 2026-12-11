"""Dump segmentation overlays: python -m app.pipeline.debug <image> <out_dir>"""

import sys
from pathlib import Path

import cv2
import numpy as np

from app.pipeline.images import load_normalized
from app.pipeline.segmentation import OpenCVSegmenter


def main(src: str, out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    img = load_normalized(Path(src).read_bytes())
    parts = OpenCVSegmenter().segment(img)
    overlay = img.copy()
    rng = np.random.default_rng(1)
    for i, p in enumerate(parts):
        color = rng.integers(60, 255, 3)
        overlay[p.mask > 0] = (0.5 * overlay[p.mask > 0] + 0.5 * color).astype(np.uint8)
        x, y, w, h = p.bbox
        cv2.imwrite(
            str(out / f"part_{i}.png"), cv2.cvtColor(img[y : y + h, x : x + w], cv2.COLOR_RGB2BGR)
        )
    cv2.imwrite(str(out / "overlay.png"), cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR))
    print(f"{len(parts)} part(s); wrote to {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
