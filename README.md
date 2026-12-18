# МАИ · Python · Лабораторная работа № 3

**Каталог объектов. Вариант «Медиатека».** Пакет для учёта аудио и видео,
поиска записей и обмена каталогами в JSON.

[Установка и примеры](lab03/README.md) · [Исходники](lab03/src/) · [Тесты](lab03/tests/) · [Отчёт](lab03/report.pdf)

## Проверка

```bash
cd lab03
uv sync --locked --no-editable --python 3.12
source .venv/bin/activate
python -m pytest
ruff check .
mypy src tests
```
