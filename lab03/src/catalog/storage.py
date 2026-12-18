"""Чтение и запись документов медиатеки."""

import json
import os
from collections.abc import Iterable, Iterator
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile

from .constants import FORMAT_VERSION
from .errors import CorruptFileError, InvalidItemError, UnsupportedVersionError
from .model import MediaItem


def write(path: Path, items: Iterable[MediaItem]) -> None:
    """Атомарно заменить файл после полной записи JSON."""
    data = {"format_version": FORMAT_VERSION, "items": [asdict(i) for i in items]}
    # Для атомарной замены оба файла должны быть на одной файловой системе.
    temp = NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False)
    try:
        with temp:
            json.dump(data, temp, ensure_ascii=False, indent=2)
            temp.write("\n")
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, path)
    except BaseException:
        Path(temp.name).unlink(missing_ok=True)
        raise


def _unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Не позволять JSON-декодеру молча затирать повторяющиеся поля."""
    result = dict(pairs)
    if len(result) != len(pairs):
        raise CorruptFileError("Повтор ключа в JSON")
    return result


def read(path: Path) -> Iterator[MediaItem]:
    """Проверить формат и восстановить записи через конструктор модели."""
    try:
        data = json.loads(
            path.read_text(encoding="utf-8"), object_pairs_hook=_unique_keys
        )
    except (ValueError, RecursionError) as error:
        raise CorruptFileError("Не удалось разобрать JSON") from error

    if not isinstance(data, dict) or type(data.get("format_version")) is not int:
        raise CorruptFileError("Ожидается объект с целой версией")
    if data["format_version"] != FORMAT_VERSION:
        raise UnsupportedVersionError(data["format_version"])
    if set(data) != {"format_version", "items"} or not isinstance(data["items"], list):
        raise CorruptFileError("Нарушена структура документа")
    for number, row in enumerate(data["items"], start=1):
        if not isinstance(row, dict):
            raise CorruptFileError(f"Запись {number}: ожидается объект")
        try:
            yield MediaItem(**row)
        except (TypeError, InvalidItemError) as error:
            raise CorruptFileError(f"Неверная запись {number}") from error
