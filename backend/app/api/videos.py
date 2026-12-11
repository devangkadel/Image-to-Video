from __future__ import annotations

from collections.abc import Iterator

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, Response, StreamingResponse
from sqlalchemy.orm import Session

from app.api.ranges import RangeNotSatisfiable, iter_file, parse_range
from app.api.schemas import CreatedOut, JobOut, VideoOut, VideoPage
from app.config import QUALITIES
from app.pipeline.images import ImageValidationError
from app.services.videos import Conflict, NotFound, VideoService, VideoWithJob
from app.storage.local import StorageError

router = APIRouter()


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


def get_service(request: Request, db: Session = Depends(get_db)) -> VideoService:
    return VideoService(db, request.app.state.storage, request.app.state.settings)


def to_out(item: VideoWithJob) -> VideoOut:
    v, j = item.video, item.job
    return VideoOut(
        id=v.id,
        title=v.title,
        status=v.status,
        has_audio=v.has_audio,
        qualities=list(v.qualities or []),
        codec=v.codec,
        mime_type=v.mime_type,
        duration_s=v.duration_s,
        image_count=v.image_count,
        created_at=v.created_at,
        thumbnail_url=f"/api/v1/videos/{v.id}/thumbnail" if v.status == "completed" else None,
        job=JobOut(id=j.id, video_id=j.video_id, state=j.state, progress=j.progress, error=j.error)
        if j
        else None,
    )


@router.post("/videos", response_model=CreatedOut, status_code=202)
async def create_video(
    request: Request,
    files: list[UploadFile] = File(...),
    title: str | None = Form(None),
    service: VideoService = Depends(get_service),
) -> CreatedOut:
    settings = request.app.state.settings
    max_bytes = settings.max_file_mb * 1024 * 1024
    if len(files) > settings.max_files:
        raise HTTPException(400, f"at most {settings.max_files} images")
    blobs: list[bytes] = []
    for f in files:
        data = await f.read(max_bytes + 1)  # never buffer more than limit + 1 byte
        blobs.append(data)
    try:
        video, job = service.create(blobs, title)
    except ImageValidationError as exc:
        raise HTTPException(exc.status, str(exc)) from exc
    request.app.state.runner.submit(job.id)
    return CreatedOut(video_id=video.id, job_id=job.id)


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(job_id: str, service: VideoService = Depends(get_service)) -> JobOut:
    try:
        j = service.get_job(job_id)
    except NotFound as exc:
        raise HTTPException(404, "job not found") from exc
    return JobOut(id=j.id, video_id=j.video_id, state=j.state, progress=j.progress, error=j.error)


@router.get("/videos", response_model=VideoPage)
def list_videos(
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=50),
    service: VideoService = Depends(get_service),
) -> VideoPage:
    items, total = service.list(page, page_size)
    return VideoPage(items=[to_out(i) for i in items], total=total, page=page, page_size=page_size)


@router.get("/videos/{video_id}", response_model=VideoOut)
def get_video(video_id: str, service: VideoService = Depends(get_service)) -> VideoOut:
    try:
        return to_out(service.get(video_id))
    except NotFound as exc:
        raise HTTPException(404, "video not found") from exc


@router.delete("/videos/{video_id}", status_code=204)
def delete_video(video_id: str, service: VideoService = Depends(get_service)) -> Response:
    try:
        service.delete(video_id)
    except NotFound as exc:
        raise HTTPException(404, "video not found") from exc
    except Conflict as exc:
        raise HTTPException(409, str(exc)) from exc
    return Response(status_code=204)


@router.get("/videos/{video_id}/thumbnail")
def thumbnail(
    video_id: str, request: Request, service: VideoService = Depends(get_service)
) -> FileResponse:
    try:
        service.get(video_id)
        path = request.app.state.storage.thumb_path(video_id)
    except (NotFound, StorageError) as exc:
        raise HTTPException(404, "video not found") from exc
    if not path.is_file():
        raise HTTPException(404, "thumbnail not available")
    return FileResponse(path, media_type="image/jpeg")


@router.api_route("/videos/{video_id}/stream", methods=["GET", "HEAD"])
def stream(
    video_id: str,
    request: Request,
    quality: str = Query("720p"),
    service: VideoService = Depends(get_service),
) -> Response:
    if quality not in QUALITIES:
        raise HTTPException(400, f"quality must be one of {', '.join(QUALITIES)}")
    try:
        video = service.get(video_id).video
    except NotFound as exc:
        raise HTTPException(404, "video not found") from exc
    if video.status != "completed" or not video.extension or not video.mime_type:
        raise HTTPException(409, "video is not ready")
    if quality not in video.qualities:
        raise HTTPException(404, "quality not available")
    try:
        path = request.app.state.storage.video_path(video_id, quality, video.extension)
    except StorageError as exc:
        raise HTTPException(404, "video not found") from exc
    if not path.is_file():
        raise HTTPException(404, "video file missing")

    size = path.stat().st_size
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "no-cache"}
    range_header = request.headers.get("range")
    if range_header:
        try:
            start, end = parse_range(range_header, size)
        except RangeNotSatisfiable:
            return Response(
                status_code=416, headers={**headers, "Content-Range": f"bytes */{size}"}
            )
        headers.update(
            {"Content-Range": f"bytes {start}-{end}/{size}", "Content-Length": str(end - start + 1)}
        )
        status = 206
    else:
        start, end, status = 0, size - 1, 200
        headers["Content-Length"] = str(size)
    if request.method == "HEAD":
        return Response(status_code=status, headers=headers, media_type=video.mime_type)
    return StreamingResponse(
        iter_file(path, start, end), status_code=status, headers=headers, media_type=video.mime_type
    )
