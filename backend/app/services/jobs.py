"""In-process job runner. Job state lives in the DB; the queue is a ThreadPoolExecutor."""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.models import Job, Video, utcnow
from app.pipeline.encoder import VideoFormat
from app.pipeline.render import render_video
from app.storage.base import Storage

log = logging.getLogger("img2vid.jobs")


class JobRunner:
    def __init__(
        self,
        settings: Settings,
        session_factory: sessionmaker[Session],
        storage: Storage,
        fmt: VideoFormat,
    ) -> None:
        self.settings = settings
        self.session_factory = session_factory
        self.storage = storage
        self.fmt = fmt
        self.pool = ThreadPoolExecutor(max_workers=settings.workers, thread_name_prefix="job")

    def recover_stuck_jobs(self) -> int:
        """Jobs left queued/processing by a previous run can never finish: mark them failed."""
        with self.session_factory() as db:
            jobs = db.scalars(select(Job).where(Job.state.in_(["queued", "processing"]))).all()
            for job in jobs:
                job.state = "failed"
                job.error = "Interrupted by server restart"
                video = db.get(Video, job.video_id)
                if video:
                    video.status = "failed"
            db.commit()
            return len(jobs)

    def submit(self, job_id: str) -> None:
        self.pool.submit(self.run, job_id)

    def shutdown(self) -> None:
        self.pool.shutdown(wait=False, cancel_futures=True)

    def run(self, job_id: str) -> None:
        with self.session_factory() as db:
            job = db.get(Job, job_id)
            video = db.get(Video, job.video_id) if job else None
            if job is None or video is None:
                return
            job.state, video.status, job.progress = "processing", "processing", 0
            db.commit()
            video_id = video.id
            last = {"p": -1}

            def on_progress(p: int) -> None:
                if p == last["p"]:
                    return
                last["p"] = p
                if job:
                    job.progress = p
                    db.commit()

            try:
                res = render_video(
                    self.storage.list_uploads(video_id),
                    lambda q: self.storage.video_path(video_id, q, self.fmt.extension),
                    self.storage.thumb_path(video_id),
                    self.fmt,
                    fps=self.settings.fps,
                    scene_seconds=self.settings.scene_seconds,
                    fade_seconds=self.settings.fade_seconds,
                    progress=on_progress,
                )
                video.qualities = res.qualities
                video.duration_s = res.duration_s
                video.codec = self.fmt.codec
                video.container = self.fmt.container
                video.extension = self.fmt.extension
                video.mime_type = self.fmt.mime_type
                video.has_audio = False
                video.status = job.state = "completed"
                job.progress = 100
            except Exception as exc:
                log.exception("job %s failed", job_id)
                db.rollback()
                job = db.get(Job, job_id)
                video = db.get(Video, video_id)
                if job and video:
                    job.state = video.status = "failed"
                    job.error = f"{type(exc).__name__}: {exc}"[:1000]
            if job:
                job.updated_at = utcnow()
            db.commit()
