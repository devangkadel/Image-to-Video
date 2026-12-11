import av
import numpy as np
import pytest

from app.config import QUALITIES
from app.pipeline.encoder import H264_MP4, VP9_WEBM, _probe, encode_frames, select_format


def test_select_format_prefers_h264_when_available():
    fmt = select_format()
    if _probe(H264_MP4):
        assert fmt == H264_MP4
    else:
        assert fmt == VP9_WEBM


def test_force_webm_falls_back():
    assert select_format(force_webm=True) == VP9_WEBM


@pytest.mark.parametrize("fmt", [H264_MP4, VP9_WEBM])
def test_encode_clip_codec_and_pixfmt(tmp_path, fmt):
    if not _probe(fmt):
        pytest.skip(f"{fmt.encoder} unavailable")
    path = tmp_path / f"clip.{fmt.extension}"
    frames = (np.full((120, 160, 3), i * 10, np.uint8) for i in range(12))
    assert encode_frames(frames, path, 160, 120, 24, fmt) == 12
    with av.open(str(path)) as c:
        v = c.streams.video[0]
        assert v.codec_context.name == fmt.codec
        assert v.codec_context.pix_fmt == "yuv420p"
        assert (v.width, v.height) == (160, 120)
        assert not c.streams.audio  # silent
        assert sum(1 for _ in c.decode(video=0)) == 12


def test_mp4_is_faststart(tmp_path):
    if not _probe(H264_MP4):
        pytest.skip("h264 unavailable")
    path = tmp_path / "c.mp4"
    encode_frames((np.zeros((64, 64, 3), np.uint8) for _ in range(5)), path, 64, 64, 24, H264_MP4)
    data = path.read_bytes()
    assert data.find(b"moov") < data.find(b"mdat")


def test_odd_dimensions_rejected(tmp_path):
    with pytest.raises(ValueError):
        encode_frames([], tmp_path / "x.mp4", 161, 120, 24, H264_MP4)


def test_quality_sizes_are_even():
    assert all(w % 2 == 0 and h % 2 == 0 for w, h in QUALITIES.values())
