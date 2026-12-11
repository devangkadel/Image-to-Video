from datetime import datetime

from pydantic import BaseModel


class JobOut(BaseModel):
    id: str
    video_id: str
    state: str
    progress: int
    error: str | None


class VideoOut(BaseModel):
    id: str
    title: str
    status: str
    has_audio: bool
    qualities: list[str]
    codec: str | None
    mime_type: str | None
    duration_s: float | None
    image_count: int
    created_at: datetime
    thumbnail_url: str | None
    job: JobOut | None


class VideoPage(BaseModel):
    items: list[VideoOut]
    total: int
    page: int
    page_size: int


class CreatedOut(BaseModel):
    video_id: str
    job_id: str
