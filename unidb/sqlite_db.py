"""Реализация интерфейсов unidb для SQLite3."""

from __future__ import annotations

import os
import sqlite3
from typing import Any

from .abstract import AbstractDatabase, logger


class SQLiteDatabase(AbstractDatabase):
    """Адаптер базы данных SQLite3."""

    @property
    def placeholder(self) -> str:
        """
        Возвращает плейсхолдер параметров для SQLite.

        Returns:
            str: Символ плейсхолдера "?".
        """
        return "?"

    def _resolve_connection_string(self, raw_value: str) -> str:
        """
        Возвращает путь к SQLite из аргумента или переменной SQLITE_DB_PATH.

        Args:
            raw_value: Явно переданный путь или значение вида "env:VAR_NAME".

        Returns:
            str: Итоговый путь к файлу SQLite.
        """
        if raw_value:
            return super()._resolve_connection_string(raw_value)
        env_value = os.getenv("SQLITE_DB_PATH")
        if not env_value:
            msg = "SQLite path is not provided and SQLITE_DB_PATH is not set in .env."
            logger.error(msg)
            raise ValueError(msg)
        return env_value

    def connect(self) -> None:
        """
        Открывает соединение SQLite и создает курсор.

        Returns:
            None: Метод ничего не возвращает.
        """
        logger.info("SQLiteDatabase.connect called")
        try:
            self.connection = sqlite3.connect(self.connection_string)
            self.connection.row_factory = sqlite3.Row
            self.cursor = self.connection.cursor()
        except Exception as exc:
            logger.exception("SQLiteDatabase.connect failed: %s", exc)
            raise

    def disconnect(self) -> None:
        """
        Закрывает курсор и соединение SQLite.

        Returns:
            None: Метод ничего не возвращает.
        """
        logger.info("SQLiteDatabase.disconnect called")
        try:
            if self.cursor is not None:
                self.cursor.close()
            if self.connection is not None:
                self.connection.close()
        except Exception as exc:
            logger.exception("SQLiteDatabase.disconnect failed: %s", exc)
            raise
        finally:
            self.cursor = None
            self.connection = None

    def commit(self) -> None:
        """
        Фиксирует текущую транзакцию SQLite.

        Returns:
            None: Метод ничего не возвращает.
        """
        logger.info("SQLiteDatabase.commit called")
        self._ensure_connected()
        try:
            self.connection.commit()
        except Exception as exc:
            logger.exception("SQLiteDatabase.commit failed: %s", exc)
            raise

    def rollback(self) -> None:
        """
        Откатывает текущую транзакцию SQLite.

        Returns:
            None: Метод ничего не возвращает.
        """
        logger.info("SQLiteDatabase.rollback called")
        self._ensure_connected()
        try:
            self.connection.rollback()
        except Exception as exc:
            logger.exception("SQLiteDatabase.rollback failed: %s", exc)
            raise

    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """
        Выполняет один SQL-запрос SQLite.

        Args:
            query: SQL-запрос.
            params: Параметры для подстановки.

        Returns:
            sqlite3.Cursor: Курсор с результатом выполнения.
        """
        logger.info("SQLiteDatabase.execute called: %s", query)
        self._ensure_connected()
        try:
            return self.cursor.execute(query, params)
        except Exception as exc:
            logger.exception("SQLiteDatabase.execute failed: %s", exc)
            raise

    def executemany(self, query: str, params_list: list[tuple]) -> sqlite3.Cursor:
        """
        Выполняет SQL-запрос SQLite для списка параметров.

        Args:
            query: SQL-запрос.
            params_list: Список наборов параметров.

        Returns:
            sqlite3.Cursor: Курсор с результатом выполнения.
        """
        logger.info("SQLiteDatabase.executemany called: %s", query)
        self._ensure_connected()
        try:
            return self.cursor.executemany(query, params_list)
        except Exception as exc:
            logger.exception("SQLiteDatabase.executemany failed: %s", exc)
            raise

    def executescript(self, script: str) -> sqlite3.Cursor:
        """
        Выполняет SQL-скрипт SQLite, содержащий несколько выражений.

        Args:
            script: SQL-скрипт.

        Returns:
            sqlite3.Cursor: Курсор с результатом выполнения.
        """
        logger.info("SQLiteDatabase.executescript called")
        self._ensure_connected()
        try:
            return self.cursor.executescript(script)
        except Exception as exc:
            logger.exception("SQLiteDatabase.executescript failed: %s", exc)
            raise

    def _row_to_dict(self, row: Any) -> dict[str, Any]:
        """
        Преобразует строку SQLite в словарь.

        Args:
            row: Строка результата.

        Returns:
            dict[str, Any]: Строка в виде словаря.
        """
        if isinstance(row, sqlite3.Row):
            return dict(row)
        if isinstance(row, dict):
            return row
        if row is None:
            return {}
        return dict(row)

    def get_tables(self) -> list[str]:
        """
        Возвращает список таблиц SQLite.

        Returns:
            list[str]: Список имен таблиц.
        """
        logger.info("SQLiteDatabase.get_tables called")
        rows = self.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        return [row["name"] for row in rows]

    def get_table_info(self, table: str) -> list[dict[str, Any]]:
        """
        Возвращает информацию о столбцах таблицы SQLite.

        Args:
            table: Имя таблицы.

        Returns:
            list[dict[str, Any]]: Описание столбцов таблицы.
        """
        logger.info("SQLiteDatabase.get_table_info called for '%s'", table)
        rows = self.execute(f"PRAGMA table_info({table})").fetchall()
        return [dict(row) for row in rows]

    def table_exists(self, table: str) -> bool:
        """
        Проверяет наличие таблицы SQLite по имени.

        Args:
            table: Имя таблицы.

        Returns:
            bool: True, если таблица существует, иначе False.
        """
        logger.info("SQLiteDatabase.table_exists called for '%s'", table)
        row = self.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1",
            (table,),
        ).fetchone()
        return row is not None
