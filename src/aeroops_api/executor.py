"""Bounded in-process background executor (no Redis/Celery required for local research)."""

from __future__ import annotations

import threading
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor


class QueueFullError(RuntimeError):
    """Raised when the bounded background execution queue is at capacity."""


class BoundedJobExecutor:
    """Bounded ThreadPoolExecutor with explicit pending-job cap and clean shutdown."""

    def __init__(self, max_workers: int = 2, max_pending_jobs: int = 20) -> None:
        self.max_workers = max_workers
        self.max_pending_jobs = max_pending_jobs
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="aeroops-job")
        self._lock = threading.Lock()
        self._in_flight: int = 0
        self._futures: dict[str, Future[None]] = {}

    @property
    def in_flight_count(self) -> int:
        with self._lock:
            return self._in_flight

    def submit(self, job_id: str, fn: Callable[[], None]) -> bool:
        """Submit job unless queue is full or job_id is already running."""
        with self._lock:
            if job_id in self._futures:
                return False
            if self._in_flight >= self.max_pending_jobs:
                raise QueueFullError(
                    f"Execution queue full ({self._in_flight}/{self.max_pending_jobs})."
                )
            self._in_flight += 1

        def _wrapped() -> None:
            try:
                fn()
            finally:
                with self._lock:
                    self._in_flight -= 1
                    self._futures.pop(job_id, None)

        fut = self._pool.submit(_wrapped)
        with self._lock:
            self._futures[job_id] = fut
        return True

    def wait_all(self, timeout: float | None = 30.0) -> None:
        """Wait for currently tracked jobs (useful in tests and graceful shutdown)."""
        with self._lock:
            futs = list(self._futures.values())
        for fut in futs:
            fut.result(timeout=timeout)

    def shutdown(self, wait: bool = True) -> None:
        self._pool.shutdown(wait=wait)
