# Architecture

See [REQUIREMENTS.md](REQUIREMENTS.md) for the source of truth.

## Overview

```
React (Vite) ──HTTP──> FastAPI /api/v1
                         api  ->  services  ->  pipeline   (pure: no HTTP, no DB)
                                      |-------> storage    (interface; LocalStorage on disk)
                                      '-------> db         (SQLAlchemy, SQLite)
                         jobs: in-process ThreadPoolExecutor, state persisted in DB
```

## Backend layout (`backend/app/`)

| Package | Responsibility |
|---|---|
| `api/` | FastAPI routers, request/response schemas, HTTP errors, Range streaming. No business logic. |
| `services/` | `VideoService` (create/list/get/delete), `JobRunner` (thread pool, progress, startup recovery). |
| `pipeline/` | Pure image/video processing. No HTTP knowledge. |
| `storage/` | `Storage` interface + `LocalStorage`. All path building and traversal protection lives here. |
| `db.py`, `models.py` | Engine/session, `Video` and `Job` tables. |
| `config.py` | Settings (env prefix `IMG2VID_`). |

## Pipeline (`app/pipeline/`)

1. `images.py` – validate magic bytes (JPEG/PNG/WebP), size, decode, EXIF-normalize, convert RGB, fit to canvas.
2. `segmentation.py` – `Segmenter` protocol + `OpenCVSegmenter` (border-colour background estimate, Otsu threshold on the
   distance map, connected components). Returns `Part(mask, bbox, area)` list.
3. `inpaint.py` – fill part holes in the background with `cv2.inpaint`.
4. `animate.py` – per scene, each part gets its own motion (drift direction/zoom/scale pulse from a deterministic
   per-part seed); background gets a slow zoom/pan. Frames are composited back-to-front.
5. `compose.py` – scenes are concatenated with cross-fades.
6. `encoder.py` – PyAV encoder. `select_format()` probes H.264 (`libx264`/`h264`) → MP4 (`yuv420p`, `+faststart`);
   otherwise VP9 → WebM. Container, extension and MIME come from the `VideoFormat` actually chosen.
7. `thumbnail.py` – Pillow JPEG thumbnail.
8. `render.py` – orchestrates 1-7, reports progress via callback, renders each quality 480p/720p/1080p.

Frames are generated lazily (generators) at the target resolution to keep memory flat; each quality is rendered
from the normalized source images (no upscaled re-encoding).

## Data model

- `videos`: id (uuid str), title, status, has_audio (false), owner_id (nullable), format fields (`container`,
  `extension`, `mime_type`, `codec`), qualities (JSON list), duration_s, image_count, created_at.
- `jobs`: id, video_id, state (`queued|processing|completed|failed`), progress (0-100), error, timestamps.

## Job lifecycle

`queued -> processing(progress%) -> completed | failed`. On startup, jobs in `processing` (and `queued`, since the
in-memory queue is lost) are marked `failed` with a restart message.

## Storage layout

```
storage/uploads/{id}/NN.<ext>
storage/videos/{id}/{quality}.<ext>
storage/videos/{id}/thumb.jpg
```

## Streaming

`GET /videos/{id}/stream` reads the stored file with a hand-written Range handler (`206`, `Content-Range`,
`Accept-Ranges: bytes`, `416` on unsatisfiable). Content-Type is the stored format's MIME type.

## Frontend (`frontend/src/`)

Pages: `UploadPage`, `LibraryPage`, `PlayerPage`. Components: `Dropzone`/`ImageList` (reorder), `VideoPlayer`
(quality switch preserving `currentTime`, mute toggle persisted in `localStorage`), states (`Loading`, `Empty`,
`ErrorState`). Data via TanStack Query; API client in `src/api.ts`.
