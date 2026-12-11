"""HTTP Range parsing and file streaming (single range, as browsers use for <video>)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

CHUNK = 1024 * 1024


class RangeNotSatisfiable(Exception):
    pass


def parse_range(header: str, size: int) -> tuple[int, int]:
    """Return inclusive (start, end). Raises RangeNotSatisfiable."""
    unit, _, spec = header.partition("=")
    if unit.strip().lower() != "bytes" or "," in spec:
        raise RangeNotSatisfiable
    start_s, _, end_s = spec.strip().partition("-")
    try:
        if start_s == "":
            suffix = int(end_s)
            if suffix <= 0:
                raise RangeNotSatisfiable
            return max(0, size - suffix), size - 1
        start = int(start_s)
        end = int(end_s) if end_s else size - 1
    except ValueError as exc:
        raise RangeNotSatisfiable from exc
    if start >= size or start > end:
        raise RangeNotSatisfiable
    return start, min(end, size - 1)


def iter_file(path: Path, start: int, end: int) -> Iterator[bytes]:
    remaining = end - start + 1
    with path.open("rb") as f:
        f.seek(start)
        while remaining > 0:
            data = f.read(min(CHUNK, remaining))
            if not data:
                break
            remaining -= len(data)
            yield data
