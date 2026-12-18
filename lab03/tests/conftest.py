"""Данные для независимых проверок."""

import pytest

from catalog import Catalog, MediaItem


@pytest.fixture
def entries() -> tuple[MediaItem, ...]:
    """Две категории, ID вне лексикографического порядка."""
    return (
        MediaItem("z", "Шум моря", "Звук", 2001, "Юлия", 120),
        MediaItem("a", "МОРЕ", "Фильм", 2010, "Пётр", 900),
        MediaItem("x", "Straße", "Звук", 1999, "Ada", 60),
    )


@pytest.fixture
def catalog(entries: tuple[MediaItem, ...]) -> Catalog:
    """Создать новую медиатеку для каждого теста."""
    result = Catalog()
    for item in entries:
        result.add(item)
    return result
