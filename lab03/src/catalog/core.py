"""Каталог с индексами по идентификатору и категории."""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from types import MappingProxyType

from . import storage
from .errors import DuplicateIDError, InvalidItemError, ItemNotFoundError
from .model import MediaItem


class Catalog:
    """Записи и результаты поиска идут в порядке добавления."""

    def __init__(self) -> None:
        """Создать пустую медиатеку."""
        self._items: dict[str, MediaItem] = {}
        self._categories: dict[str, dict[str, MediaItem]] = {}

    def __len__(self) -> int:
        """Вернуть число записей."""
        return len(self._items)

    def __iter__(self) -> Iterator[MediaItem]:
        """Обойти записи от первой добавленной к последней."""
        return iter(self._items.values())

    def __contains__(self, item_id: object) -> bool:
        """Проверить наличие идентификатора."""
        return isinstance(item_id, str) and item_id in self._items

    def add(self, item: MediaItem) -> None:
        """Включить новую запись в оба индекса."""
        if type(item) is not MediaItem:
            raise InvalidItemError("Ожидается MediaItem")
        if item.item_id in self:
            raise DuplicateIDError(item.item_id)
        self._items[item.item_id] = item
        self._categories.setdefault(item.category, {})[item.item_id] = item

    def get(self, item_id: str) -> MediaItem:
        """Получить запись по ключу словаря."""
        try:
            return self._items[item_id]
        except KeyError as error:
            raise ItemNotFoundError(item_id) from error

    def remove(self, item_id: str) -> MediaItem:
        """Удалить запись из обоих индексов и вернуть её."""
        item = self.get(item_id)
        del self._items[item_id]
        group = self._categories[item.category]
        del group[item_id]
        if not group:
            del self._categories[item.category]
        return item

    def find_by_category(self, category: str) -> list[MediaItem]:
        """Вернуть новый список записей с точным совпадением категории."""
        return list(self._categories.get(category, {}).values())

    def find_by_name(self, query: str) -> list[MediaItem]:
        """Найти подстроку без учёта регистра."""
        needle = query.casefold()
        return [item for item in self if needle in item.name.casefold()]

    def view(self) -> Mapping[str, MediaItem]:
        """Предоставить доступ по ID только для чтения с учётом изменений."""
        return MappingProxyType(self._items)

    def save(self, path: str | Path) -> None:
        """Записать медиатеку в JSON."""
        storage.write(Path(path), self)

    def load(self, path: str | Path) -> None:
        """Заменить содержимое после полной проверки документа."""
        incoming = Catalog()
        for item in storage.read(Path(path)):
            incoming.add(item)
        self._replace(incoming)

    def _replace(self, other: "Catalog") -> None:
        """Сохранить привязку ранее выданных view к словарю."""
        self._items.clear()
        self._items.update(other._items)
        self._categories = other._categories

    @contextmanager
    def transaction(self) -> Iterator["Catalog"]:
        """Откатить изменения в памяти при выходе с исключением."""
        snapshot = Catalog()
        for item in self:
            snapshot.add(item)
        try:
            yield self
        except BaseException:
            self._replace(snapshot)
            raise
