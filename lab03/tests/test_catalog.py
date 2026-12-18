"""Контракт модели, индексов и транзакций."""

from collections.abc import Callable
from dataclasses import FrozenInstanceError, replace
from typing import Any
from unittest.mock import patch

import pytest

from catalog import Catalog, MediaItem
from catalog.errors import (
    CatalogError,
    DuplicateIDError,
    InvalidItemError,
    ItemNotFoundError,
)
from catalog.main import main


@pytest.mark.parametrize("year", [1, 9999])
def test_limits(year: int) -> None:
    """Допустимы граничные годы и секунда записи."""
    item = MediaItem("0", "A", "B", year, "C", 1)
    assert (item.year, item.duration_seconds) == (year, 1)


@pytest.mark.parametrize("field", ["item_id", "name", "category", "author"])
@pytest.mark.parametrize("bad", ["", " \t", None, 42, "\ud800"])
def test_text(entries: tuple[MediaItem, ...], field: str, bad: Any) -> None:
    """Некорректная строка отклоняется ещё конструктором."""
    with pytest.raises(InvalidItemError):
        replace(entries[0], **{field: bad})


@pytest.mark.parametrize("field", ["year", "duration_seconds"])
@pytest.mark.parametrize("bad", [0, -1, True, 1.0, "1", None])
def test_numbers(entries: tuple[MediaItem, ...], field: str, bad: Any) -> None:
    """Числовые поля требуют положительных целых."""
    with pytest.raises(InvalidItemError):
        replace(entries[0], **{field: bad})


def test_large_year(entries: tuple[MediaItem, ...]) -> None:
    """Год за границей диапазона."""
    with pytest.raises(InvalidItemError):
        replace(entries[0], year=10000)


def test_empty() -> None:
    """Нет записей, удаление и чтение сообщают об ошибке."""
    empty = Catalog()
    assert len(empty) == 0 and list(empty) == [] and "a" not in empty
    assert empty.find_by_name("") == empty.find_by_category("") == []
    for operation in (empty.get, empty.remove):
        with pytest.raises(ItemNotFoundError) as caught:
            operation("a")
        assert isinstance(caught.value, CatalogError)


def test_add_returns_none(entries: tuple[MediaItem, ...]) -> None:
    """Добавление меняет каталог и возвращает None."""
    catalog = Catalog()
    add: Callable[[MediaItem], object] = catalog.add
    assert add(entries[0]) is None
    assert list(catalog) == [entries[0]]


def test_case_sensitive_ids(catalog: Catalog, entries: tuple[MediaItem, ...]) -> None:
    """Два ID, отличающиеся регистром, обозначают разные записи."""
    upper = replace(entries[0], item_id="Z")
    catalog.add(upper)
    assert catalog.get("Z") == upper
    assert catalog.get("z") == entries[0]
    assert catalog.remove("Z") == upper
    assert tuple(catalog) == entries


def test_remove_missing(catalog: Catalog, entries: tuple[MediaItem, ...]) -> None:
    """Неудачное удаление из непустого каталога сохраняет оба индекса."""
    with pytest.raises(ItemNotFoundError):
        catalog.remove("missing")
    assert tuple(catalog) == entries
    assert catalog.find_by_category("Звук") == [entries[0], entries[2]]


def test_get_by_key(catalog: Catalog, entries: tuple[MediaItem, ...]) -> None:
    """Подменить индекс так, чтобы записи были доступны только по ключу."""
    records = catalog.view()
    with patch.object(catalog, "_items", spec_set=dict) as index:
        index.__getitem__.side_effect = records.__getitem__
        index.get.side_effect = records.get
        assert catalog.get("x") == entries[2]
        with pytest.raises(ItemNotFoundError):
            catalog.get("absent")


def test_wrong_object(catalog: Catalog) -> None:
    """Посторонний объект не попадает в каталог."""
    bad: Any = {}
    with pytest.raises(InvalidItemError):
        catalog.add(bad)
    assert len(catalog) == 3


def test_duplicate(catalog: Catalog, entries: tuple[MediaItem, ...]) -> None:
    """Даже при смене категории нельзя занять существующий ID."""
    with pytest.raises(DuplicateIDError):
        catalog.add(replace(entries[0], category="Клип"))
    assert catalog.get("z") == entries[0]
    assert catalog.find_by_category("Клип") == []
    assert tuple(catalog) == entries


def test_order_and_indexes(catalog: Catalog, entries: tuple[MediaItem, ...]) -> None:
    """Удаление и повторная вставка меняют порядок и обе группы."""
    first, second, third = entries
    assert tuple(catalog) == tuple(catalog) == entries
    assert len(catalog) == 3 and "z" in catalog and "Z" not in catalog
    assert catalog.find_by_category("Звук") == [first, third]
    assert catalog.remove("z") == first
    assert "z" not in catalog and len(catalog) == 2
    with pytest.raises(ItemNotFoundError):
        catalog.get("z")
    assert catalog.find_by_category("Звук") == [third]
    new = replace(first, category="Фильм")
    catalog.add(new)
    assert list(catalog) == [second, third, new]
    assert catalog.find_by_category("Фильм") == [second, new]
    catalog.remove("x")
    assert catalog.find_by_category("Звук") == []


def test_search(catalog: Catalog, entries: tuple[MediaItem, ...]) -> None:
    """Подстрока, Unicode, пустой запрос и независимые списки."""
    matches = catalog.find_by_name("мОр")
    assert matches == list(entries[:2])
    matches.clear()
    catalog.find_by_category("Звук").pop()
    assert catalog.find_by_name("") == list(entries)
    assert catalog.find_by_category("Звук") == [entries[0], entries[2]]
    assert catalog.find_by_name("STRASSE") == [entries[2]]
    assert catalog.find_by_name("404") == catalog.find_by_category("звук") == []


def test_view(catalog: Catalog) -> None:
    """Запрещены изменение словаря и изменение самой записи."""
    view: Any = catalog.view()
    with pytest.raises(TypeError):
        view["new"] = view["a"]
    with pytest.raises(FrozenInstanceError):
        view["a"].category = "Клип"
    catalog.remove("a")
    assert list(view) == ["z", "x"]


def test_nested_transactions(catalog: Catalog) -> None:
    """Внутренний откат не отменяет внешнего удаления."""
    with catalog.transaction() as current:
        current.remove("x")
        with pytest.raises(DuplicateIDError), current.transaction():
            current.remove("a")
            current.add(current.get("z"))
        assert list(current.view()) == ["z", "a"]
    assert list(catalog.view()) == ["z", "a"]


def test_demo(capsys: pytest.CaptureFixture[str]) -> None:
    """Проверить вывод демонстрации."""
    main()
    output = capsys.readouterr()
    assert output.out == "Всего записей: 2\nЗвуки леса — А. Орлов, 180 с\n"
    assert output.err == ""


def test_duration_limit(entries: tuple[MediaItem, ...]) -> None:
    """Слишком большое число не должно ломать последующее сохранение."""
    assert replace(entries[0], duration_seconds=2**63 - 1).duration_seconds == 2**63 - 1
    for value in (2**63, 10**4400):
        with pytest.raises(InvalidItemError):
            replace(entries[0], duration_seconds=value)
