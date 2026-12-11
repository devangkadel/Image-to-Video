from pathlib import Path

import numpy as np
from PIL import Image


def save_thumbnail(frame: np.ndarray, path: Path, max_width: int = 480) -> None:
    img = Image.fromarray(frame)
    if img.width > max_width:
        img = img.resize(
            (max_width, round(img.height * max_width / img.width)), Image.Resampling.LANCZOS
        )
    img.save(path, "JPEG", quality=85)
