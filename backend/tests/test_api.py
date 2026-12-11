import time

import av
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from tests.conftest import make_shapes_array, to_bytes


@pytest.fixture
def client(tmp_path):
    settings = Settings(
        storage_dir=tmp_path / "storage",
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        fps=8,
        scene_seconds=1.0,
        fade_seconds=0.25,
        workers=1,
    )
    with TestClient(create_app(settings)) as c:
        c.settings = settings  # type: ignore[attr-defined]
        yield c


def upload(client, n=2, **kw):
    files = [
        ("files", (f"i{i}.png", to_bytes(make_shapes_array(flip=bool(i))), "image/png"))
        for i in range(n)
    ]
    return client.post("/api/v1/videos", files=files, **kw)


def wait_done(client, job_id, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        j = client.get(f"/api/v1/jobs/{job_id}").json()
        if j["state"] in ("completed", "failed"):
            return j
        time.sleep(0.2)
    raise AssertionError("job timed out")


@pytest.fixture
def done(client):
    r = upload(client, data={"title": "demo"})
    assert r.status_code == 202
    ids = r.json()
    assert wait_done(client, ids["job_id"])["state"] == "completed"
    return ids


def test_health(client):
    body = client.get("/api/v1/health").json()
    assert body["status"] == "ok" and body["video_format"]["codec"] in ("h264", "vp9")


def test_upload_poll_metadata(client, done):
    v = client.get(f"/api/v1/videos/{done['video_id']}").json()
    assert v["status"] == "completed" and v["has_audio"] is False and v["title"] == "demo"
    assert v["qualities"] == ["480p", "720p", "1080p"] and v["job"]["progress"] == 100
    assert v["mime_type"] in ("video/mp4", "video/webm")
    t = client.get(f"/api/v1/videos/{done['video_id']}/thumbnail")
    assert t.status_code == 200 and t.headers["content-type"] == "image/jpeg"


def test_stream_full_and_range(client, done, tmp_path):
    vid = done["video_id"]
    url = f"/api/v1/videos/{vid}/stream?quality=720p"
    full = client.get(url)
    assert full.status_code == 200 and full.headers["accept-ranges"] == "bytes"
    size = len(full.content)
    assert full.headers["content-type"].startswith(("video/mp4", "video/webm"))

    r = client.get(url, headers={"Range": "bytes=0-99"})
    assert r.status_code == 206 and r.content == full.content[:100]
    assert r.headers["content-range"] == f"bytes 0-99/{size}"
    r = client.get(url, headers={"Range": f"bytes={size - 50}-"})
    assert r.status_code == 206 and r.content == full.content[-50:]
    r = client.get(url, headers={"Range": "bytes=-10"})
    assert r.status_code == 206 and r.content == full.content[-10:]
    assert client.get(url, headers={"Range": f"bytes={size + 5}-"}).status_code == 416
    assert client.get(url, headers={"Range": "bytes=abc"}).status_code == 416

    out = tmp_path / "dl.bin"
    out.write_bytes(full.content)
    with av.open(
        str(out), format=client.get("/api/v1/health").json()["video_format"]["container"]
    ) as c:
        s = c.streams.video[0]
        assert s.codec_context.pix_fmt == "yuv420p" and not c.streams.audio
        assert s.codec_context.name == client.get("/api/v1/health").json()["video_format"]["codec"]


def test_stream_errors(client, done):
    vid = done["video_id"]
    assert client.get(f"/api/v1/videos/{vid}/stream?quality=999p").status_code == 400
    assert client.get("/api/v1/videos/" + "0" * 32 + "/stream").status_code == 404
    assert client.get("/api/v1/videos/..%2F..%2Fetc/stream").status_code == 404


def test_library_pagination_and_delete(client, done):
    r2 = upload(client).json()
    wait_done(client, r2["job_id"])
    page = client.get("/api/v1/videos?page=1&page_size=1").json()
    assert page["total"] == 2 and len(page["items"]) == 1
    assert (
        client.get("/api/v1/videos?page=2&page_size=1").json()["items"][0]["id"] == done["video_id"]
    )
    assert client.get("/api/v1/videos?page=0").status_code == 422

    storage = client.app.state.storage
    assert (storage.root / "videos" / done["video_id"]).exists()
    assert client.delete(f"/api/v1/videos/{done['video_id']}").status_code == 204
    assert client.get(f"/api/v1/videos/{done['video_id']}").status_code == 404
    assert client.get(f"/api/v1/videos/{done['video_id']}/stream").status_code == 404
    assert not (storage.root / "videos" / done["video_id"]).exists()
    assert not (storage.root / "uploads" / done["video_id"]).exists()
    assert client.delete(f"/api/v1/videos/{done['video_id']}").status_code == 404


def test_upload_validation(client):
    bad = client.post("/api/v1/videos", files=[("files", ("x.png", b"GIF89a....", "image/png"))])
    assert bad.status_code == 415
    mixed = client.post(
        "/api/v1/videos",
        files=[
            ("files", ("a.png", to_bytes(make_shapes_array()), "image/png")),
            ("files", ("b.png", b"<script>", "image/png")),
        ],
    )
    assert mixed.status_code == 415
    assert client.get("/api/v1/videos").json()["total"] == 0  # nothing partially created
    big = b"\x89PNG\r\n\x1a\n" + b"0" * (client.settings.max_file_mb * 1024 * 1024 + 10)
    assert (
        client.post("/api/v1/videos", files=[("files", ("b.png", big, "image/png"))]).status_code
        == 413
    )
    assert client.post("/api/v1/videos").status_code == 422
    many = [("files", ("a.png", to_bytes(make_shapes_array()), "image/png"))] * 11
    assert client.post("/api/v1/videos", files=many).status_code == 400
    # filename with traversal is ignored entirely
    evil = [("files", ("../../evil.png", to_bytes(make_shapes_array()), "image/png"))]
    r = client.post("/api/v1/videos", files=evil)
    assert r.status_code == 202
    wait_done(client, r.json()["job_id"])
    assert not (client.app.state.storage.root.parent / "evil.png").exists()


def test_unknown_job_404(client):
    assert client.get("/api/v1/jobs/nope").status_code == 404


def test_startup_marks_stuck_jobs_failed(tmp_path):
    settings = Settings(storage_dir=tmp_path / "s", database_url=f"sqlite:///{tmp_path / 't.db'}")
    with TestClient(create_app(settings)) as c:
        runner = c.app.state.runner
        from app.models import Job, Video

        with runner.session_factory() as db:
            v = Video(title="x", status="processing", qualities=[], image_count=1)
            db.add(v)
            db.flush()
            j = Job(video_id=v.id, state="processing", progress=40)
            db.add(j)
            db.commit()
            jid = j.id
    with TestClient(create_app(settings)) as c:
        j = c.get(f"/api/v1/jobs/{jid}").json()
        assert j["state"] == "failed" and "restart" in j["error"]
