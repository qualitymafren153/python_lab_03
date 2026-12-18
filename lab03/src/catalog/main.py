"""Демонстрация медиатеки без внешних файлов."""

from .core import Catalog
from .model import MediaItem


def main() -> None:
    """Показать добавление и поиск по фрагменту названия."""
    catalog = Catalog()
    catalog.add(MediaItem("m2", "Звуки леса", "Аудио", 2024, "А. Орлов", 180))
    catalog.add(MediaItem("m1", "Море", "Видео", 2023, "О. Волкова", 95))
    print(f"Всего записей: {len(catalog)}")
    for item in catalog.find_by_name("ЛЕС"):
        print(f"{item.name} — {item.author}, {item.duration_seconds} с")


if __name__ == "__main__":
    main()
