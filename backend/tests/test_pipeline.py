import numpy as np
import pytest

from app.pipeline.animate import Scene
from app.pipeline.compose import crossfade_scenes, total_frames
from app.pipeline.images import ImageValidationError, load_normalized, validate_upload
from app.pipeline.inpaint import inpaint_background
from app.pipeline.segmentation import OpenCVSegmenter, whole_image_part
from tests.conftest import BG, make_shapes_array, to_bytes


def centroid(mask: np.ndarray) -> tuple[float, float]:
    ys, xs = np.nonzero(mask)
    return float(xs.mean()), float(ys.mean())


def test_segmenter_finds_three_distinct_parts(shapes):
    parts = OpenCVSegmenter().segment(shapes)
    assert len(parts) == 3
    cents = sorted(centroid(p.mask) for p in parts)
    expected = [(130, 130), (320, 335), (470, 140)]
    for (cx, cy), (ex, ey) in zip(cents, expected, strict=True):
        assert abs(cx - ex) < 15 and abs(cy - ey) < 20
    # masks do not overlap
    total = sum((p.mask > 0).astype(int) for p in parts)
    assert total.max() == 1


def test_segmenter_uniform_image_is_single_whole_part():
    img = np.full((200, 300, 3), 128, np.uint8)
    parts = OpenCVSegmenter().segment(img)
    assert len(parts) == 1 and parts[0].area == 200 * 300


def test_inpaint_removes_shapes_from_background(shapes):
    parts = OpenCVSegmenter().segment(shapes)
    bg = inpaint_background(shapes, parts)
    for y, x in [(130, 130), (140, 470), (335, 320)]:
        assert np.abs(bg[y, x].astype(int) - np.array(BG)).max() < 25


def test_inpaint_leaves_no_specks_at_sharp_tips(shapes):
    parts = OpenCVSegmenter().segment(shapes)
    bg = inpaint_background(shapes, parts)
    green = (bg[..., 1] > 150) & (bg[..., 0] < 100) & (bg[..., 2] < 120)
    assert green.sum() == 0


def test_inpaint_whole_image_part_returns_blur(shapes):
    bg = inpaint_background(shapes, [whole_image_part(shapes)])
    assert bg.shape == shapes.shape


def test_parts_animate_independently(shapes):
    parts = OpenCVSegmenter().segment(shapes)
    bg = inpaint_background(shapes, parts)
    scene = Scene(shapes, parts, bg, 640, 480)
    first, last = scene.render(0.0), scene.render(1.0)

    def color_centroid(frame, ch):
        other = [c for c in range(3) if c != ch]
        m = (frame[..., ch] > 150) & (frame[..., other[0]] < 100) & (frame[..., other[1]] < 120)
        return np.array(centroid(m))

    # red (ch 0), green (ch 1), blue (ch 2)
    moves = [color_centroid(last, c) - color_centroid(first, c) for c in range(3)]
    for mv in moves:
        assert np.linalg.norm(mv) > 5  # every part really moved
    for i in range(3):
        for j in range(i + 1, 3):
            assert np.linalg.norm(moves[i] - moves[j]) > 8  # and differently


def test_crossfade_frame_count(shapes):
    parts = OpenCVSegmenter().segment(shapes)
    bg = inpaint_background(shapes, parts)
    scenes = [Scene(shapes, parts, bg, 320, 240, i) for i in range(3)]
    frames = list(crossfade_scenes(scenes, 20, 4))
    assert len(frames) == total_frames(3, 20, 4) == 52
    assert all(f.shape == (240, 320, 3) and f.dtype == np.uint8 for f in frames)


def test_validate_upload_magic_bytes():
    png = to_bytes(make_shapes_array())
    assert validate_upload(png, 10**7).ext == "png"
    assert validate_upload(to_bytes(make_shapes_array(), "JPEG"), 10**7).ext == "jpg"
    assert validate_upload(to_bytes(make_shapes_array(), "WEBP"), 10**7).ext == "webp"
    with pytest.raises(ImageValidationError) as e:
        validate_upload(b"<html>not an image</html>", 10**7)
    assert e.value.status == 415
    with pytest.raises(ImageValidationError) as e:
        validate_upload(png, 10)
    assert e.value.status == 413


def test_load_normalized_rejects_truncated_and_caps_size():
    png = to_bytes(make_shapes_array())
    with pytest.raises(ImageValidationError):
        load_normalized(png[:60])
    big = to_bytes(np.zeros((100, 4000, 3), np.uint8))
    assert load_normalized(big).shape[1] == 1920
