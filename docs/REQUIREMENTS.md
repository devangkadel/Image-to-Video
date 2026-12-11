# Requirements (source of truth)

> Original brief: build a local/demo "Image-to-Video" web app from scratch. The sections below are the
> original specification, saved verbatim. Future features must stay consistent with them.

## Requirements
- Generate a video from multiple uploaded images.
- A single image can contain multiple parts. Detect the distinct parts and animate each one in the video.
- Store the finished video on disk in a suitable browser-playable format.
- Expose an API that serves the stored video so the frontend can stream it (HTTP Range support for seeking).
- Frontend: image upload, stream the generated video, a library of all generated videos (each streamable), a quality selector, and a mute/unmute button.
- Include a README and the standard .md files and skills.
- Include a requirements .md file so future features can reference the original requirements without re-explaining them.

## Decisions (append to docs/REQUIREMENTS.md)
- Inception-stage local/demo app, not production. Keep it simple.
- No audio generated. Videos are silent. The UI has only a working mute/unmute button (preference saved in localStorage). Keep a `has_audio=false` field for later.
- No auth. Add a nullable `owner_id` on records for later.
- Light segmentation: OpenCV only (no GPU, no heavy models), behind a pluggable `Segmenter` interface.
- No external tools: all media conversion must be done by Python libraries installed via pip. Do not use the FFmpeg CLI, subprocess calls to media tools, or anything that needs a system install.

## Stack
- Backend: Python 3.12, FastAPI, SQLAlchemy + Alembic, SQLite, OpenCV (opencv-python-headless), NumPy, Pillow, and PyAV (`av`, pip wheels with bundled encoders) for all video encoding.
- Frontend: React, TypeScript, Vite, Tailwind, TanStack Query, native HTML5 `<video>`.
- Background jobs: in-process ThreadPoolExecutor with job state in the DB. No Celery, Redis or Docker.
- Tests and tooling: pytest, ruff, mypy, Vitest, ESLint.
- Prerequisites are Python 3.12 and Node 20+ only.

## Video format
- Preferred: silent H.264 (yuv420p, faststart) in MP4, encoded in-process with PyAV.
- At startup and in a test, verify the encoder is available. If H.264 is not available, fall back to VP9 in WebM.
- Make the container, file extension and Content-Type configurable and driven by the format actually produced.
- Never use OpenCV VideoWriter for the final output (its codecs are often not browser-playable).

## Architecture
- Backend layers: api -> services -> pipeline (no HTTP knowledge) / storage (behind an interface) / db.
- Pipeline: validate and normalize images -> segment parts (OpenCV) -> animate each part independently (parallax/zoom/pan) with the background inpainted -> cross-fade scenes -> encode silent video at 480p/720p/1080p plus a thumbnail (Pillow).
- Job states: queued -> processing (with progress %) -> completed | failed. On startup, mark jobs stuck in processing as failed.
- Storage: `storage/uploads/{id}/` and `storage/videos/{id}/{quality}.<ext>` plus `thumb.jpg`.

## API (/api/v1)
- POST /videos: multipart upload of images; returns video_id and job_id.
- GET /jobs/{id}: state and progress.
- GET /videos: paginated library.
- GET /videos/{id}: metadata and available qualities.
- GET /videos/{id}/stream?quality=720p: video with Range support (206).
- GET /videos/{id}/thumbnail.
- DELETE /videos/{id}.
- GET /health.
- Validate file type by magic bytes, enforce size limits, and prevent path traversal.

## Frontend
- Upload page: drag-and-drop, preview, reorder, progress polling.
- Library page: grid of videos, delete, pagination.
- Player: quality switch that keeps the playback position, plus a mute/unmute toggle.
- Loading, empty and error states throughout.

## Docs and skills to create
- README.md, CLAUDE.md, CONTRIBUTING.md, CHANGELOG.md, docs/REQUIREMENTS.md, docs/ARCHITECTURE.md, docs/API.md.
- .claude/skills/ with add-feature, run-tests and pipeline-debug (each a SKILL.md with frontmatter).
- CLAUDE.md must contain the rule: "Before adding or changing any feature, read docs/REQUIREMENTS.md and docs/ARCHITECTURE.md, keep changes consistent, and update the docs and CHANGELOG."
- A Makefile with install, backend, frontend, test and lint targets.

## Phases
1. Scaffold the repo and write all the docs and skills.
2. Backend foundation (config, DB, models, migrations, storage, health).
3. Pipeline modules with unit tests using synthetic images that have distinct shapes. Include a test that encodes a short clip with PyAV and verifies the codec and pixel format by reopening the file with PyAV.
4. Services, job runner and API routes, with tests covering upload, poll, stream, Range request and delete.
5. Frontend with tests.
6. End to end: upload sample images, confirm the output plays and has the expected codec, check that Range requests return 206, and run all tests and linters. Fix any failures.

## Done when
- Multiple images produce a silent browser-playable video at multiple qualities, with different parts of each image animating independently.
- The UI supports upload, progress, streaming, the library, quality change and mute/unmute.
- All tests and lint checks pass.
- Nothing outside pip and npm packages is needed to run it.
- The app runs with `make install`, then `make backend` and `make frontend`.

## Working rules from the brief
- Don't add features beyond this spec. If something is ambiguous, pick the simplest option and note it in docs/DECISIONS.md.
