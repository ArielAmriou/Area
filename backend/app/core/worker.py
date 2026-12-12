"""Workers: threads that empty the hook queue inside the API process.

They are started and stopped by the FastAPI lifespan in app/main.py, after and
before the scheduler (app/core/scheduler.py), which fills the queue.
"""

import queue
import threading
from collections.abc import Callable

from app.modules.hooks import HookCheck, hook_queue, run_hook_check
from app.modules.hooks.hook_queue import HookQueue

WORKER_COUNT = 4
"""Checks run in parallel. Raise it if checks wait on slow services."""

POLL_SECONDS = 1.0
"""How long a worker waits for a check before looking at the stop signal."""


def worker_loop(
    stop: threading.Event,
    checks: HookQueue = hook_queue,
    handle: Callable[[HookCheck], None] = run_hook_check,
) -> None:
    """Take checks from the queue and handle them until `stop` is set.

    A failing check never stops the thread. done() is always
    called, so the hook can be queued again at its next run.
    """
    while not stop.is_set():
        try:
            check = checks.get(timeout=POLL_SECONDS)
        except queue.Empty:
            continue
        try:
            handle(check)
        except Exception:  # noqa: BLE001, S110 - TODO: log it once logging is added
            pass  # a failing check must not stop the thread
        finally:
            checks.done(check)


class Workers:
    """A group of worker threads that share one stop signal."""

    def __init__(self, count: int = WORKER_COUNT) -> None:
        self._stop = threading.Event()
        # daemon: a check stuck on a slow service does not block the shutdown.
        self._threads = [
            threading.Thread(
                target=worker_loop,
                args=(self._stop,),
                name=f"hook-worker-{i}",
                daemon=True,
            )
            for i in range(count)
        ]

    def start(self) -> None:
        for thread in self._threads:
            thread.start()

    def stop(self, timeout: float = 10.0) -> None:
        """Ask the workers to stop and wait for the checks they are running."""
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=timeout)
