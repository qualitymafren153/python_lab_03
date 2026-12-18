"""Ошибки медиатеки."""


class CatalogError(Exception):
    """Базовая ошибка каталога."""


class InvalidItemError(CatalogError):
    """Нарушены требования к записи."""


class DuplicateIDError(CatalogError):
    """Идентификатор уже занят."""


class ItemNotFoundError(CatalogError):
    """В каталоге нет указанного идентификатора."""


class UnsupportedVersionError(CatalogError):
    """Версия документа не поддерживается."""


class CorruptFileError(CatalogError):
    """Нарушена структура или целостность данных."""
