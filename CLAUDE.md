# CLAUDE.md

Local/demo Image-to-Video app (FastAPI + React). Silent videos only.

**Before adding or changing any feature, read docs/REQUIREMENTS.md and docs/ARCHITECTURE.md, keep changes consistent, and update the docs and CHANGELOG.**

## Hard constraints (from docs/REQUIREMENTS.md)
- Everything installs via pip/npm. No FFmpeg CLI, no `subprocess` to media tools, no Docker/Redis/Celery.
- Final video encoding uses PyAV only. Never OpenCV `VideoWriter`.
- Layering: api -> services -> pipeline / storage / db. `pipeline/` has no HTTP or DB knowledge.
- Don't add features beyond the spec. Record ambiguity choices in docs/DECISIONS.md.

## Commands
`make install` · `make backend` · `make frontend` · `make test` · `make lint`

## Layout
`backend/app/{api,services,pipeline,storage}` · `backend/tests` · `frontend/src` · `docs/` · `.claude/skills/`

## Conventions
- Python: ruff + mypy (strict-ish), type hints everywhere. TS: ESLint, strict mode.
- Tests accompany every change. Pipeline tests use synthetic images with distinct shapes.
- Config via `IMG2VID_*` env vars (`backend/app/config.py`).
