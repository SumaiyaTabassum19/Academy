"""URL slugs.

`slugify` is lossy by design — two different names can reduce to the same slug
("C++ Basics" and "C Basics" both give "c-basics"), and a slug is a unique key
in every table that has one. So callers must not use `slugify` alone; use
`unique_slug`, which asks the database and suffixes on collision.
"""

import re
from collections.abc import Awaitable, Callable

MAX_SLUG_LENGTH = 200


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    text = re.sub(r"^-+|-+$", "", text)
    return text[:MAX_SLUG_LENGTH].rstrip("-")


async def unique_slug(text: str, taken: Callable[[str], Awaitable[bool]], limit: int = 1000) -> str:
    """A slug for `text` that `taken` says is free.

    Suffixes `-2`, `-3`, … on collision. The suffix is trimmed out of the base
    rather than appended past the column width, so a very long title cannot
    produce a slug that fails to insert.

    `taken` must exclude the row being renamed, or an update that leaves the
    title alone would walk the slug to `-2`.
    """
    base = slugify(text) or "untitled"
    if not await taken(base):
        return base

    for suffix in range(2, limit + 2):
        tail = f"-{suffix}"
        candidate = f"{base[: MAX_SLUG_LENGTH - len(tail)].rstrip('-')}{tail}"
        if not await taken(candidate):
            return candidate

    raise RuntimeError(f"Could not find a free slug for {text!r} after {limit} attempts.")
