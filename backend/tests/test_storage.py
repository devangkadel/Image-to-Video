import pytest

from app.storage.local import LocalStorage, StorageError


def test_paths_and_traversal(tmp_path):
    s = LocalStorage(tmp_path)
    vid = "a" * 32
    assert s.video_path(vid, "720p", "mp4") == tmp_path.resolve() / "videos" / vid / "720p.mp4"
    for bad in ["../etc", "a" * 31, "..", "a" * 32 + "/x", ""]:
        with pytest.raises(StorageError):
            s.thumb_path(bad)
    with pytest.raises(StorageError):
        s.video_path(vid, "../../x", "mp4")
    with pytest.raises(StorageError):
        s.save_upload(vid, 0, "../x", b"")


def test_save_list_delete(tmp_path):
    s = LocalStorage(tmp_path)
    vid = "b" * 32
    s.save_upload(vid, 0, "png", b"x")
    s.save_upload(vid, 1, "jpg", b"y")
    assert [p.name for p in s.list_uploads(vid)] == ["00.png", "01.jpg"]
    s.thumb_path(vid).write_bytes(b"t")
    s.delete_video(vid)
    assert s.list_uploads(vid) == [] and not (tmp_path / "videos" / vid).exists()


def test_fresh_checkout_creates_missing_db_directory(tmp_path):
    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.main import create_app

    settings = Settings(
        storage_dir=tmp_path / "does" / "not" / "exist",
        database_url=f"sqlite:///{tmp_path / 'also' / 'missing' / 'app.db'}",
    )
    with TestClient(create_app(settings)) as c:
        assert c.get("/api/v1/health").status_code == 200
