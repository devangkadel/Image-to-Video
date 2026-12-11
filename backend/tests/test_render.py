import av

from app.pipeline.encoder import select_format
from app.pipeline.render import render_video
from tests.conftest import make_shapes_array, to_bytes


def test_render_video_end_to_end(tmp_path):
    paths = []
    for i in range(2):
        p = tmp_path / f"{i}.png"
        p.write_bytes(to_bytes(make_shapes_array(flip=bool(i))))
        paths.append(p)
    fmt = select_format()
    seen: list[int] = []
    res = render_video(
        paths,
        lambda q: tmp_path / f"{q}.{fmt.extension}",
        tmp_path / "thumb.jpg",
        fmt,
        fps=10,
        scene_seconds=1.0,
        fade_seconds=0.3,
        qualities={"480p": (320, 180), "720p": (640, 360)},
        progress=seen.append,
    )
    assert res.qualities == ["480p", "720p"] and res.part_counts == [3, 3]
    assert seen[-1] == 100 and seen == sorted(seen)
    assert (tmp_path / "thumb.jpg").stat().st_size > 0
    for q, size in [("480p", (320, 180)), ("720p", (640, 360))]:
        with av.open(str(tmp_path / f"{q}.{fmt.extension}")) as c:
            v = c.streams.video[0]
            assert (v.width, v.height) == size
            assert v.codec_context.name == fmt.codec
