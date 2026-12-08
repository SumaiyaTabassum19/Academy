"""Slug generation.

`slugify` is lossy and `slug` is UNIQUE, so every caller must go through
`unique_slug`. These tests pin the collision behaviour the migration's SQL
backfill also implements — the two must agree, or a category created after the
migration can collide with one created by it.
"""

import pytest

from app.core.slugify import MAX_SLUG_LENGTH, slugify, unique_slug


def _taken(*existing: str):
    async def check(slug: str) -> bool:
        return slug in existing

    return check


def test_slugify_normalises_case_punctuation_and_spacing() -> None:
    assert slugify("  C++ Basics!  ") == "c-basics"
    assert slugify("Data   Science") == "data-science"
    assert slugify("already-a-slug") == "already-a-slug"
    assert slugify("under_scores_too") == "under-scores-too"


def test_slugify_is_lossy_which_is_why_unique_slug_exists() -> None:
    """The exact case the migration backfill has to survive."""
    assert slugify("C++ Basics") == slugify("C Basics") == "c-basics"


@pytest.mark.asyncio
async def test_a_free_slug_is_used_unchanged() -> None:
    assert await unique_slug("Data Science", _taken()) == "data-science"


@pytest.mark.asyncio
async def test_a_collision_is_suffixed() -> None:
    assert await unique_slug("C Basics", _taken("c-basics")) == "c-basics-2"


@pytest.mark.asyncio
async def test_suffixes_keep_climbing_past_an_existing_suffix() -> None:
    assert await unique_slug("C Basics", _taken("c-basics", "c-basics-2", "c-basics-3")) == "c-basics-4"


@pytest.mark.asyncio
async def test_a_title_with_nothing_sluggable_falls_back() -> None:
    assert await unique_slug("!!!", _taken()) == "untitled"
    assert await unique_slug("???", _taken("untitled")) == "untitled-2"


@pytest.mark.asyncio
async def test_a_very_long_title_stays_within_the_column() -> None:
    """The suffix is trimmed *out of* the base, not appended past the width —
    otherwise a long title produces a slug that fails to insert."""
    long_title = "Bangladesh " * 40

    first = await unique_slug(long_title, _taken())
    second = await unique_slug(long_title, _taken(first))

    assert len(first) <= MAX_SLUG_LENGTH
    assert len(second) <= MAX_SLUG_LENGTH
    assert second != first
    assert second.endswith("-2")


@pytest.mark.asyncio
async def test_a_slug_never_ends_in_a_hyphen() -> None:
    assert not (await unique_slug("Bangladesh " * 40, _taken())).endswith("-")


@pytest.mark.asyncio
async def test_a_rename_can_keep_its_own_slug() -> None:
    """`taken` excludes the row being renamed, so re-saving an unchanged title
    does not walk the slug to -2."""

    async def taken_excluding_self(slug: str) -> bool:
        return False

    assert await unique_slug("Data Science", taken_excluding_self) == "data-science"
