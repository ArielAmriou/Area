"""In-memory queue of hooks waiting to be checked.

The scheduler (app/scheduler.py) puts due hooks in it, and the workers take
them out. It lives in the API process: its content is lost when the process
stops, and each API process has its own queue.
"""

import queue
import threading
from dataclasses import dataclass


@dataclass(frozen=True)
class HookCheck:
    """One hook to check."""

    hook_id: int
    workflow_id: int


class HookQueue:
    """Thread-safe FIFO queue that holds each hook at most once.

    A hook stays "pending" from put() until done(), so a hook whose check is
    still waiting or running is not queued a second time.
    """

    def __init__(self) -> None:
        self._queue: queue.Queue[HookCheck] = queue.Queue()
        self._pending: set[int] = set()
        self._lock = threading.Lock()

    def put(self, item: HookCheck) -> bool:
        """Queue a check. Returns False if this hook is already pending."""
        with self._lock:
            if item.hook_id in self._pending:
                return False
            self._pending.add(item.hook_id)
        self._queue.put(item)
        return True

    def get(self, timeout: float | None = None) -> HookCheck:
        """Take the oldest check, waiting up to `timeout` seconds.

        Raises queue.Empty if nothing arrives in time.
        """
        return self._queue.get(timeout=timeout)

    def done(self, item: HookCheck) -> None:
        """Mark a check as finished, so the hook can be queued again."""
        with self._lock:
            self._pending.discard(item.hook_id)

    def __len__(self) -> int:
        return self._queue.qsize()


hook_queue = HookQueue()
"""The queue shared by the scheduler and the workers of this process."""
