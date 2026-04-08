"""Реализация интерфейсов unidb для PostgreSQL."""

from __future__ import annotations

import os
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor

from .abstract import AbstractDatabase, logger


class PostgreSQLDatabase(AbstractDatabase):
    """Адаптер базы данных PostgreSQL."""

    @property
    def placeholder(self) -> str:
        """
        Возвращает плейсхолдер параметров для PostgreSQL.

        Returns:
            str: Шаблон плейсхолдера "%s".
        """
        return "%s"

    def _resolve_connection_string(self, raw_value: str) -> str:
        """
        Возвращает DSN из аргумента или переменной POSTGRES_DSN.

        Args:
            raw_value: Явно переданный DSN или значение вида "env:VAR_NAME".

        Returns:
            str: Итоговый DSN для подключения.
        """
        if raw_value:
            return super()._resolve_connection_string(raw_value)
        env_value = os.getenv("POSTGRES_DSN")
        if not env_value:
            msg = "PostgreSQL DSN is not provided and POSTGRES_DSN is not set in .env."
            logger.error(msg)
            raise ValueError(msg)
        return env_value

    def connect(self) -> None:
        """
        Открывает соединение PostgreSQL и создает курсор словарного типа.

        Returns:
            None: Метод ничего не возвращает.
        """
        logger.info("PostgreSQLDatabase.connect called")
        try:
            self.connection = psycopg2.connect(self.connection_string)
            self.cursor = self.connection.cursor(cursor_factory=RealDictCursor)
        except Exception as exc:
            logger.exception("PostgreSQLDatabase.connect failed: %s", exc)
            raise

    def disconnect(self) -> None:
        """
        Закрывает курсор и соединение PostgreSQL.

        Returns:
            None: Метод ничего не возвращает.
        """
        logger.info("PostgreSQLDatabase.disconnect called")
        try:
            if self.cursor is not None:
                self.cursor.close()
            if self.connection is not None:
                self.connection.close()
        except Exception as exc:
            logger.exception("PostgreSQLDatabase.disconnect failed: %s", exc)
            raise
        finally:
            self.cursor = None
            self.connection = None

    def commit(self) -> None:
        """
        Фиксирует текущую транзакцию PostgreSQL.

        Returns:
            None: Метод ничего не возвращает.
        """
        logger.info("PostgreSQLDatabase.commit called")
        self._ensure_connected()
        try:
            self.connection.commit()
        except Exception as exc:
            logger.exception("PostgreSQLDatabase.commit failed: %s", exc)
            raise

    def rollback(self) -> None:
        """
        Откатывает текущую транзакцию PostgreSQL.

        Returns:
            None: Метод ничего не возвращает.
        """
        logger.info("PostgreSQLDatabase.rollback called")
        self._ensure_connected()
        try:
            self.connection.rollback()
        except Exception as exc:
            logger.exception("PostgreSQLDatabase.rollback failed: %s", exc)
            raise

    def execute(self, query: str, params: tuple = ()) -> Any:
        """
        Выполняет один SQL-запрос PostgreSQL.

        Args:
            query: SQL-запрос.
            params: Параметры для подстановки.

        Returns:
            Any: Курсор PostgreSQL с результатом выполнения.
        """
        logger.info("PostgreSQLDatabase.execute called: %s", query)
        self._ensure_connected()
        try:
            self.cursor.execute(query, params)
            return self.cursor
        except Exception as exc:
            logger.exception("PostgreSQLDatabase.execute failed: %s", exc)
            raise

    def executemany(self, query: str, params_list: list[tuple]) -> Any:
        """
        Выполняет SQL-запрос PostgreSQL для списка параметров.

        Args:
            query: SQL-запрос.
            params_list: Список наборов параметров.

        Returns:
            Any: Курсор PostgreSQL с результатом выполнения.
        """
        logger.info("PostgreSQLDatabase.executemany called: %s", query)
        self._ensure_connected()
        try:
            self.cursor.executemany(query, params_list)
            return self.cursor
        except Exception as exc:
            logger.exception("PostgreSQLDatabase.executemany failed: %s", exc)
            raise

    def executescript(self, script: str) -> Any:
        """
        Выполняет SQL-скрипт PostgreSQL как набор выражений.

        Args:
            script: SQL-скрипт.

        Returns:
            Any: Курсор PostgreSQL с результатом выполнения.
        """
        logger.info("PostgreSQLDatabase.executescript called")
        self._ensure_connected()
        try:
            for statement in script.split(";"):
                sql = statement.strip()
                if sql:
                    self.cursor.execute(sql)
            return self.cursor
        except Exception as exc:
            logger.exception("PostgreSQLDatabase.executescript failed: %s", exc)
            raise

    def _row_to_dict(self, row: Any) -> dict[str, Any]:
        """
        Преобразует строку результата PostgreSQL в словарь.

        Args:
            row: Строка результата.

        Returns:
            dict[str, Any]: Строка в виде словаря.
        """
        if isinstance(row, dict):
            return row
        if row is None:
            return {}
        return dict(row)

    def insert(self, table: str, data: dict[str, Any]) -> int:
        """
        Вставляет запись и возвращает значение поля id.

        Args:
            table: Имя таблицы.
            data: Словарь вида {имя_столбца: значение}.

        Returns:
            int: Значение поля id вставленной записи.
        """
        logger.info("PostgreSQLDatabase.insert called for '%s'", table)
        columns = list(data.keys())
        placeholders = ", ".join([self.placeholder] * len(columns))
        columns_sql = ", ".join(columns)
        values = tuple(data[col] for col in columns)
        query = f"INSERT INTO {table} ({columns_sql}) VALUES ({placeholders}) RETURNING id"
        row = self.execute(query, values).fetchone()
        self.commit()
        if row is None:
            return 0
        return int(self._row_to_dict(row)["id"])

    def get_tables(self) -> list[str]:
        """
        Возвращает список таблиц схемы public.

        Returns:
            list[str]: Список имен таблиц.
        """
        logger.info("PostgreSQLDatabase.get_tables called")
        rows = self.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            ORDER BY table_name
            """
        ).fetchall()
        return [row["table_name"] for row in rows]

    def get_table_info(self, table: str) -> list[dict[str, Any]]:
        """
        Возвращает информацию о столбцах таблицы PostgreSQL.

        Args:
            table: Имя таблицы.

        Returns:
            list[dict[str, Any]]: Описание столбцов таблицы.
        """
        logger.info("PostgreSQLDatabase.get_table_info called for '%s'", table)
        rows = self.execute(
            """
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s
            ORDER BY ordinal_position
            """,
            (table,),
        ).fetchall()
        return [dict(row) for row in rows]

    def table_exists(self, table: str) -> bool:
        """
        Проверяет наличие таблицы в схеме public.

        Args:
            table: Имя таблицы.

        Returns:
            bool: True, если таблица существует, иначе False.
        """
        logger.info("PostgreSQLDatabase.table_exists called for '%s'", table)
        row = self.execute(
            """
            SELECT 1
            FROM information_schema.tables
            WHERE table_schema = 'public' AND table_name = %s
            LIMIT 1
            """,
            (table,),
        ).fetchone()
        return row is not None
