# Decisions (ambiguities resolved with the simplest option)

- **Python/Node provisioning**: spec lists Python 3.12 and Node 20+ as prerequisites. Development here used
  project-local copies in `.tools/` (git-ignored); `PYTHON` can be overridden in the Makefile (`make install PYTHON=...`).
- **Scene duration**: 3 s per image at 24 fps with 0.5 s cross-fades. Constants in `config.py`.
- **Segmentation**: classical OpenCV (blur → background color estimate from border pixels → distance map → Otsu →
  morphology → connected components). Max 5 parts per image, min area 0.5% of image. If nothing is found the
  whole image is one part, so animation always works.
- **Canvas / qualities**: output is 16:9 per quality (854x480, 1280x720, 1920x1080); images are letterboxed over a
  blurred copy of themselves. Sizes are even for yuv420p.
- **Upload limits**: 10 files, 10 MiB each.
- **Library lists all videos**, including processing/failed ones, so progress is visible; only completed ones are playable.
- **Queued jobs on restart** are also marked failed (queue is in-memory), in addition to `processing`.
- **Migrations**: Alembic runs at app startup (`upgrade head`); tests also go through the real migration on a temp DB.
- **Pagination**: page/page_size, default 12, max 50.
- **Quality selection on the player** lists only qualities that exist for that video.
- **Mute**: preference in `localStorage` (`muted`), default muted=false; the video has no audio track, so the button
  only toggles the element's `muted` property.
- **Encoder probe uses a temp file**: `+faststart` rewrites the file, so it cannot be probed into an in-memory buffer.
- **macOS duplicate-library warning**: `opencv-python-headless` and `av` both bundle `libavdevice`; macOS prints an
  harmless `objc[...] Class AVF... is implemented in both` message at import. Not fixed (would need dropping a wheel).
- **Inpaint hole is grown** (~1/60 of the longest side) so thin shape tips clipped by low-res segmentation do not remain as specks.
- **Delete of a queued/processing video returns 409**.
