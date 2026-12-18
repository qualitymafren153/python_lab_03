"""Проверки формата на временных файлах."""

import json
from pathlib import Path
from typing import TextIO
from unittest.mock import patch

import pytest

from catalog import Catalog, MediaItem
from catalog.errors import CorruptFileError, DuplicateIDError, UnsupportedVersionError


def sample() -> dict[str, object]:
    """Независимый пример записи формата 1."""
    return dict(
        item_id="n",
        name="Ночь",
        category="Клип",
        year=2015,
        author="Лев",
        duration_seconds=97,
    )


def test_round_trip(
    tmp_path: Path, catalog: Catalog, entries: tuple[MediaItem, ...]
) -> None:
    """Все поля, порядок, индекс и ранее выданное представление."""
    path = tmp_path / "медиа.json"
    catalog.save(path)
    restored = Catalog()
    view = restored.view()
    restored.load(str(path))
    assert tuple(restored) == entries
    assert list(view) == ["z", "a", "x"]
    assert restored.find_by_category("Звук") == [entries[0], entries[2]]


def test_format(tmp_path: Path, catalog: Catalog) -> None:
    """Сверить документ с вручную заданной схемой."""
    path = tmp_path / "data"
    document = {"format_version": 1, "items": [sample()]}
    path.write_text(json.dumps(document), encoding="utf-8")
    catalog.load(path)
    assert list(catalog) == [MediaItem("n", "Ночь", "Клип", 2015, "Лев", 97)]
    assert catalog.find_by_category("Звук") == []
    catalog.save(path)
    assert json.loads(path.read_text(encoding="utf-8")) == document
    Catalog().save(path)
    catalog.load(path)
    assert not catalog and catalog.find_by_category("Клип") == []


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"\xff",
        b"{",
        b"[]",
        b"null",
        b"{}",
        b'{"format_version":1}',
        b'{"format_version":true,"items":[]}',
        b'{"format_version":1.0,"items":[]}',
        b'{"format_version":1,"items":{}}',
        b'{"format_version":1,"items":[],"items":[]}',
        b'{"format_version":1,"items":[],"extra":null}',
    ],
)
def test_corrupt(tmp_path: Path, catalog: Catalog, raw: bytes) -> None:
    """Неверные кодировка, синтаксис или схема."""
    path = tmp_path / "bad"
    path.write_bytes(raw)
    with pytest.raises(CorruptFileError):
        catalog.load(path)
    assert list(catalog.view()) == ["z", "a", "x"]


def test_missing_file(tmp_path: Path, catalog: Catalog) -> None:
    """Сохранить ошибку файловой системы при отсутствии файла."""
    with pytest.raises(FileNotFoundError):
        catalog.load(tmp_path / "missing")
    assert len(catalog) == 3


@pytest.mark.parametrize("version", [-1, 0, 2, 99])
def test_unsupported_version(
    tmp_path: Path, catalog: Catalog, entries: tuple[MediaItem, ...], version: int
) -> None:
    """Отклонять как более ранние, так и будущие версии."""
    path = tmp_path / "unknown.json"
    document = {"format_version": version, "items": []}
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(UnsupportedVersionError):
        catalog.load(path)
    assert tuple(catalog) == entries


@pytest.mark.parametrize("existing", [False, True])
def test_interrupted_write(tmp_path: Path, catalog: Catalog, existing: bool) -> None:
    """После частичной записи не должно остаться обрезанного файла."""
    path = tmp_path / "catalog.json"
    original = b'{"format_version":1,"items":[]}'
    if existing:
        path.write_bytes(original)

    def interrupt(data: object, stream: TextIO, **options: object) -> None:
        """Прервать запись после первого символа JSON."""
        stream.write("{")
        stream.flush()
        raise OSError("write interrupted")

    with (
        patch("json.dump", interrupt),
        pytest.raises(OSError, match="write interrupted"),
    ):
        catalog.save(path)

    if existing:
        assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == ([path] if existing else [])


@pytest.mark.parametrize("operation", ["os.fsync", "os.replace"])
def test_failed_save(tmp_path: Path, catalog: Catalog, operation: str) -> None:
    """Сбой синхронизации или замены не уничтожает предыдущий документ."""
    path = tmp_path / "media.json"
    Catalog().save(path)
    original = path.read_bytes()
    with (
        patch(operation, side_effect=OSError("save failed")),
        pytest.raises(OSError, match="save failed"),
    ):
        catalog.save(path)
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]

    catalog.save(path)
    restored = Catalog()
    restored.load(path)
    assert list(restored) == list(catalog)
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize(
    "middle", [None, {}, sample() | {"year": False}, sample() | {"extra": 1}, sample()]
)
def test_atomic_load(
    tmp_path: Path, catalog: Catalog, entries: tuple[MediaItem, ...], middle: object
) -> None:
    """После правильной строки ошибка не меняет ни один индекс."""
    path = tmp_path / "partial"
    rows = [sample(), middle, sample() | {"item_id": "last"}]
    path.write_text(json.dumps({"format_version": 1, "items": rows}), encoding="utf-8")
    view = catalog.view()
    expected = DuplicateIDError if middle == sample() else CorruptFileError
    with pytest.raises(expected):
        catalog.load(path)
    assert tuple(catalog) == tuple(view.values()) == entries
    assert catalog.get("a") == entries[1]
    assert catalog.find_by_category("Клип") == []
    assert catalog.find_by_category("Звук") == [entries[0], entries[2]]


def test_rollback(
    tmp_path: Path, catalog: Catalog, entries: tuple[MediaItem, ...]
) -> None:
    """Внешнее исключение отменяет даже успешную загрузку."""
    path = tmp_path / "empty"
    Catalog().save(path)
    view = catalog.view()
    with pytest.raises(RuntimeError, match="stop"), catalog.transaction():
        catalog.load(path)
        catalog.add(MediaItem("new", "A", "B", 1, "C", 1))
        raise RuntimeError("stop")
    assert tuple(view.values()) == tuple(catalog) == entries
    assert catalog.find_by_category("B") == []
    assert catalog.find_by_category("Фильм") == [entries[1]]
