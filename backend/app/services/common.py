"""Small helpers shared by the module services (schemes, scholarships, jobs, universities)."""

import asyncio
import math
import re
from collections.abc import Callable, Coroutine, Iterable, Sequence
from typing import Any, TypeVar

T = TypeVar("T")


def slugify(name: str, max_length: int = 150) -> str:
    """'Benazir Kafaalat (2025)' -> 'benazir-kafaalat-2025'."""
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-")[:max_length]


def jsonable(value: Any) -> Any:
    """Dates and datetimes as ISO strings, so change logs can be stored as JSON."""
    return value.isoformat() if hasattr(value, "isoformat") else value


def parse_ids(raw: str | None, limit: int) -> list[int]:
    """Digits from a comma-separated id list ("1,2, 3"); at most `limit` ids."""
    return [int(x) for x in re.findall(r"\d+", raw or "")][:limit]


def paginate(rows: Sequence[T], page: int, page_size: int) -> tuple[Sequence[T], int, int]:
    """Return (rows on this page, total, total_pages)."""
    total = len(rows)
    start = (page - 1) * page_size
    return rows[start:start + page_size], total, max(1, math.ceil(total / page_size))


def value_counts(values: Iterable[str | None]) -> list[dict[str, Any]]:
    """[{"value": v, "count": n}, ...], most common first; empty values are skipped."""
    out: dict[str, int] = {}
    for v in values:
        if v:
            out[v] = out.get(v, 0) + 1
    return [{"value": k, "count": n} for k, n in sorted(out.items(), key=lambda kv: (-kv[1], kv[0]))]


def apply_changes(record: Any, data: dict[str, Any]) -> dict[str, list[Any]]:
    """Set each changed field on `record`; return {field: [old, new]} for the change log.

    An empty slug in an update means "keep the current one".
    """
    changes: dict[str, list[Any]] = {}
    for key, value in data.items():
        if key == "slug" and not value:
            continue
        old = getattr(record, key)
        if old != value:
            changes[key] = [jsonable(old), jsonable(value)]
            setattr(record, key, value)
    return changes


class ManualRun:
    """Allows at most one admin-triggered background run (verification, data collection) at a time."""

    def __init__(self, lock: asyncio.Lock):
        self._lock = lock  # held by the scheduled run of the same job
        self._task: asyncio.Task | None = None

    @property
    def busy(self) -> bool:
        return self._lock.locked() or (self._task is not None and not self._task.done())

    def start(self, job: Callable[[], Coroutine[Any, Any, Any]]) -> bool:
        """Start `job` in the background; False if a run is already in progress."""
        if self.busy:
            return False
        self._task = asyncio.create_task(job())
        return True
