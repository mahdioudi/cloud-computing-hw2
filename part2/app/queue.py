"""Queue stored as one name per line."""

from __future__ import annotations

import fcntl
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TextIO


@contextmanager
def _exclusive_lock(file: TextIO) -> Iterator[None]:
    """Lock the queue file across threads and processes."""
    fcntl.flock(file.fileno(), fcntl.LOCK_EX)
    try:
        yield
    finally:
        fcntl.flock(file.fileno(), fcntl.LOCK_UN)


def join(path: str | Path, name: str) -> int:
    """Append one person and return the ticket number."""
    if not isinstance(name, str):
        raise TypeError("Name must be a string")

    if "\n" in name or "\r" in name:
        raise ValueError("Name cannot contain a newline")

    clean_name = name.strip()

    if not clean_name or len(clean_name) > 40:
        raise ValueError("Name must contain 1 to 40 characters")

    queue_path = Path(path)
    queue_path.parent.mkdir(parents=True, exist_ok=True)

    with queue_path.open("a+", encoding="utf-8") as file, _exclusive_lock(file):
        file.seek(0)
        content = file.read()

        ticket = len(content.splitlines()) + 1

        file.seek(0, os.SEEK_END)

        if content and not content.endswith(("\n", "\r")):
            file.write("\n")

        file.write(clean_name + "\n")
        file.flush()

        return ticket


def take(path: str | Path) -> str:
    """Remove and return the first name."""
    queue_path = Path(path)

    try:
        file = queue_path.open("r+", encoding="utf-8")
    except FileNotFoundError as exc:
        raise LookupError("Queue is empty") from exc

    with file, _exclusive_lock(file):
        file.seek(0)
        names = file.read().splitlines()

        if not names or not names[0]:
            raise LookupError("Queue is empty")

        first_name = names[0]
        remaining = names[1:]

        file.seek(0)
        file.truncate()

        if remaining:
            file.write("\n".join(remaining) + "\n")

        file.flush()

        return first_name
