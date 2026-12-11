from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/health")
def health(request: Request) -> dict[str, object]:
    fmt = request.app.state.video_format
    return {
        "status": "ok",
        "video_format": {
            "codec": fmt.codec,
            "container": fmt.container,
            "extension": fmt.extension,
            "mime_type": fmt.mime_type,
        },
    }
