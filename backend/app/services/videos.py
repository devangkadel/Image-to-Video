from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Job, Video
from app.pipeline.images import ImageValidationError, validate_upload
from app.storage.base import Storage


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


@dataclass
class VideoWithJob:
    video: Video
    job: Job | None


class VideoService:
    def __init__(self, db: Session, storage: Storage, settings: Settings) -> None:
        self.db, self.storage, self.settings = db, storage, settings

    def create(self, files: list[bytes], title: str | None) -> tuple[Video, Job]:
        if not files:
            raise ImageValidationError("at least one image is required", status=400)
        if len(files) > self.settings.max_files:
            raise ImageValidationError(f"at most {self.settings.max_files} images", status=400)
        max_bytes = self.settings.max_file_mb * 1024 * 1024
        kinds = [validate_upload(data, max_bytes) for data in files]  # validate all before writing

        video = Video(
            title=(title or "Untitled video").strip()[:200] or "Untitled video",
            image_count=len(files),
            qualities=[],
            status="queued",
        )
        self.db.add(video)
        self.db.flush()
        job = Job(video_id=video.id, state="queued", progress=0)
        self.db.add(job)
        for i, (data, kind) in enumerate(zip(files, kinds, strict=True)):
            self.storage.save_upload(video.id, i, kind.ext, data)
        self.db.commit()
        return video, job

    def get(self, video_id: str) -> VideoWithJob:
        video = self.db.get(Video, video_id)
        if video is None:
            raise NotFound(video_id)
        return VideoWithJob(video, self._job_for(video_id))

    def get_job(self, job_id: str) -> Job:
        job = self.db.get(Job, job_id)
        if job is None:
            raise NotFound(job_id)
        return job

    def _job_for(self, video_id: str) -> Job | None:
        return self.db.scalars(
            select(Job).where(Job.video_id == video_id).order_by(Job.created_at.desc())
        ).first()

    def list(self, page: int, page_size: int) -> tuple[list[VideoWithJob], int]:
        total = self.db.scalar(select(func.count()).select_from(Video)) or 0
        videos = self.db.scalars(
            select(Video)
            .order_by(Video.created_at.desc(), Video.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return [VideoWithJob(v, self._job_for(v.id)) for v in videos], total

    def delete(self, video_id: str) -> None:
        video = self.db.get(Video, video_id)
        if video is None:
            raise NotFound(video_id)
        if video.status in ("queued", "processing"):
            raise Conflict("video is still being generated")
        for job in self.db.scalars(select(Job).where(Job.video_id == video_id)):
            self.db.delete(job)
        self.db.delete(video)
        self.db.commit()
        self.storage.delete_video(video_id)
