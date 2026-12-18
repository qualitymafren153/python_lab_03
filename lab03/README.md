# МАИ · Python · Лабораторная работа № 3

**Каталог объектов. Вариант «Медиатека».** Пакет для учёта аудио и видео,
поиска записей и обмена каталогами в JSON.

## Установка и запуск

Нужны uv и Python 3.12 или новее. Выполняйте команды из папки с этим README.
Первая команда создаёт .venv и устанавливает пакет и инструменты из uv.lock.

```sh
uv sync --locked --python 3.12 --no-editable
source .venv/bin/activate
python -m catalog.main
```

Демонстрация выводит число записей (2) и результат поиска «ЛЕС» («Звуки леса»).
Пример сохранения и загрузки во временной папке для bash или zsh

```sh
python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from catalog import Catalog, MediaItem

library = Catalog()
library.add(MediaItem("a1", "Море", "Видео", 2023, "О. Волкова", 95))
with TemporaryDirectory() as folder:
    path = Path(folder) / "media.json"
    library.save(path)
    restored = Catalog()
    restored.load(path)
    print(restored.get("a1").name)
PY
```

После изменения исходников повторите `uv sync --locked --no-editable`.

## Проверки

```sh
python -m pytest -q
ruff check .
ruff format --check .
mypy src tests
```

## Контракт

- В src/catalog/model.py описана неизменяемая MediaItem. Поля item_id, name,
  category и author — строки UTF-8 хотя бы с одним непробельным символом.
  Пробелы сохраняются. Год year от 1 до 9999, длительность duration_seconds
  от 1 до 2⁶³ − 1. Оба значения целые, bool исключён.
- В core.py реализован Catalog. ID и категория сравниваются точно.
  add возвращает None, get и remove возвращают запись.
  Итерация и поиск следуют порядку добавления,
  повторная вставка после удаления помещает запись в конец. find_by_category
  использует отдельный индекс. find_by_name ищет подстроку через casefold,
  пустой запрос находит всё. Оба метода возвращают новые списки.
- view() показывает актуальное соответствие ID и записей только для чтения.
  Блок with library.transaction() сохраняет изменения при нормальном выходе
  и откатывает их при выходе с исключением. Записанные файлы откат не затрагивает.
- storage.py сохраняет UTF-8 JSON с полями format_version (целое 1) и items
  (массив объектов со всеми шестью полями). Лишние и повторные ключи запрещены.
  save записывает временный файл в той же папке, синхронизирует его с диском,
  закрывает и атомарно заменяет целевой файл через os.replace. При ошибке
  записи предыдущий файл сохраняется. Нужны права на запись в папку.
  load заменяет каталог в памяти только после проверки всего документа.
- errors.py содержит наследников CatalogError. Ошибки модели дают InvalidItemError,
  повтор ID при добавлении или загрузке — DuplicateIDError, отсутствие записи —
  ItemNotFoundError, неизвестная целая версия — UnsupportedVersionError,
  повреждение данных — CorruptFileError. Ошибки файловой системы остаются OSError.
- constants.py задаёт границы и версию, [src/main.py](src/main.py) запускает демонстрацию,
  tests/ — проверки модели, каталога и формата. Результаты приведены в report.pdf.
