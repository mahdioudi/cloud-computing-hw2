"""Process-safe file-backed queue."""

from __future__ import annotations

import fcntl
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


@contextmanager
def _queue_lock(queue_path: Path) -> Iterator[None]:
    """Acquire an exclusive process-level lock for the queue."""
    lock_path = queue_path.parent / "queue.lock"

    with lock_path.open("a+", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def _read_queue(queue_path: Path) -> str:
    """Read the complete queue."""
    try:
        return queue_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def _atomic_write(queue_path: Path, content: str) -> None:
    """Write queue contents through an atomic file replacement."""
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{queue_path.name}.",
        suffix=".tmp",
        dir=queue_path.parent,
    )

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as temp_file:
            temp_file.write(content)
            temp_file.flush()
            os.fsync(temp_file.fileno())

        os.replace(temp_name, queue_path)

    except BaseException:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def join(path: str | Path, name: str) -> int:
    """Append a person and return a unique ticket number."""
    if not isinstance(name, str):
        raise TypeError("Name must be a string")

    if "\n" in name or "\r" in name:
        raise ValueError("Name cannot contain a newline")

    clean_name = name.strip()

    if not clean_name or len(clean_name) > 40:
        raise ValueError("Name must contain 1 to 40 characters")

    queue_path = Path(path)
    queue_path.parent.mkdir(parents=True, exist_ok=True)

    with _queue_lock(queue_path):
        content = _read_queue(queue_path)

        ticket = len(content.splitlines()) + 1

        separator = ""
        if content and not content.endswith(("\n", "\r")):
            separator = "\n"

        new_content = content + separator + clean_name + "\n"

        _atomic_write(queue_path, new_content)

        return ticket


def take(path: str | Path) -> str:
    """Remove and return the first person from the queue."""
    queue_path = Path(path)
    queue_path.parent.mkdir(parents=True, exist_ok=True)

    with _queue_lock(queue_path):
        content = _read_queue(queue_path)
        names = content.splitlines()

        if not names or not names[0]:
            raise LookupError("Queue is empty")

        first_name = names[0]
        remaining = names[1:]

        new_content = "\n".join(remaining)
        if remaining:
            new_content += "\n"

        _atomic_write(queue_path, new_content)

        return first_name
