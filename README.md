# Image-to-Video (local demo)

Upload several images → get a silent, browser-playable video where each detected part of every image animates
independently (parallax / zoom / pan), with cross-fades between images. Local/demo app, no auth, no audio.

## Prerequisites
Python 3.12 and Node 20+. Nothing else (video encoding is done in-process by PyAV from pip wheels).

## Run
```bash
make install
make backend     # http://localhost:8000  (API docs at /docs)
make frontend    # http://localhost:5173
```
Open http://localhost:5173, drop images, wait for the job, then play from the library.

Without system Python 3.12/Node: `source .envrc.local-tools` first (uses `./.tools`).

## Test / lint
```bash
make test
make lint
```

## Output
H.264 (yuv420p, faststart) in MP4; falls back to VP9/WebM if H.264 is unavailable (`GET /api/v1/health` shows
what is used). Qualities: 480p, 720p, 1080p. Stored in `storage/` (git-ignored).

## Docs
[Requirements](docs/REQUIREMENTS.md) · [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) ·
[Decisions](docs/DECISIONS.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)
