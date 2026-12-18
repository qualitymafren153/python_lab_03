"""Запись аудио или видео."""

from dataclasses import dataclass

from .constants import MAX_DURATION_SECONDS, MAX_YEAR
from .errors import InvalidItemError


@dataclass(frozen=True, slots=True)
class MediaItem:
    """Неизменяемая запись медиатеки."""

    item_id: str
    name: str
    category: str
    year: int
    author: str
    duration_seconds: int

    def __post_init__(self) -> None:
        """Проверить поля до передачи записи в каталог."""
        for field in ("item_id", "name", "category", "author"):
            value = getattr(self, field)
            if type(value) is not str or not value.strip():
                raise InvalidItemError(f"{field}: нужна непустая строка")
            try:
                value.encode("utf-8")
            except UnicodeEncodeError as error:
                raise InvalidItemError(f"{field}: неверный Unicode") from error

        # bool наследует int, но не является годом или длительностью.
        if type(self.year) is not int or not 1 <= self.year <= MAX_YEAR:
            raise InvalidItemError(f"Год должен быть целым от 1 до {MAX_YEAR}")
        if (
            type(self.duration_seconds) is not int
            or not 1 <= self.duration_seconds <= MAX_DURATION_SECONDS
        ):
            raise InvalidItemError(
                f"Длительность должна быть целой от 1 до {MAX_DURATION_SECONDS}"
            )
