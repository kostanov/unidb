"""Единый пакет для работы с SQLite3 и PostgreSQL."""

from .abstract import AbstractCursor, AbstractDatabase
from .postgres_db import PostgreSQLDatabase
from .sqlite_db import SQLiteDatabase

__all__ = [
    "AbstractCursor",
    "AbstractDatabase",
    "SQLiteDatabase",
    "PostgreSQLDatabase",
]
