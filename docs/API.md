# API (`/api/v1`)

Interactive docs: `http://localhost:8000/docs`.

| Method | Path | Description |
|---|---|---|
| GET | `/health` | `{status, video_format:{codec,container,extension,mime_type}}` |
| POST | `/videos` | multipart field `files` (1..N images), optional `title`. → `202 {video_id, job_id}` |
| GET | `/jobs/{id}` | `{id, video_id, state, progress, error}` |
| GET | `/videos?page=1&page_size=12` | `{items, total, page, page_size}` (newest first, completed and in-progress) |
| GET | `/videos/{id}` | metadata + `qualities` + `has_audio` + `mime_type` + `job` |
| GET | `/videos/{id}/stream?quality=720p` | video bytes; supports `Range` (206), `416` on bad range |
| GET | `/videos/{id}/thumbnail` | JPEG |
| DELETE | `/videos/{id}` | `204`; removes DB rows and files |

## Errors
`{ "detail": "message" }` with 400 (bad upload / bad quality), 404, 413 (too large), 415 (not an image by magic bytes),
416 (range), 422 (validation).

## Upload limits
Max 10 files, 10 MiB each (configurable via `IMG2VID_MAX_FILES`, `IMG2VID_MAX_FILE_MB`). Type is determined by
magic bytes (JPEG, PNG, WebP), never by filename or client content-type.
