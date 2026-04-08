"""Абстрактные интерфейсы и общий CRUD для баз данных."""

from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from typing import Any

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("unidb")
if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


class AbstractCursor(ABC):
    """Абстрактный курсор для операций с базой данных."""

    @abstractmethod
    def fetchone(self) -> Any:
        """
        Возвращает одну запись.

        Returns:
            Any: Одна строка результата или None, если строк больше нет.
        """

    @abstractmethod
    def fetchall(self) -> list[Any]:
        """
        Возвращает все записи.

        Returns:
            list[Any]: Список строк результата.
        """

    @property
    @abstractmethod
    def rowcount(self) -> int:
        """
        Количество строк, затронутых последней операцией.

        Returns:
            int: Количество затронутых строк.
        """

    @property
    @abstractmethod
    def lastrowid(self) -> int | None:
        """
        Идентификатор последней вставленной строки, если доступен.

        Returns:
            int | None: Идентификатор вставленной строки или None.
        """

    @abstractmethod
    def close(self) -> None:
        """
        Закрывает ресурсы курсора.

        Returns:
            None: Метод ничего не возвращает.
        """


class AbstractDatabase(ABC):
    """Базовый класс адаптеров БД с общей CRUD-логикой."""

    def __init__(self, connection_string: str) -> None:
        """
        Инициализирует объект БД и сразу открывает соединение.

        Args:
            connection_string: Строка подключения или ссылка на переменную окружения
                в формате "env:VAR_NAME".

        Returns:
            None: Метод ничего не возвращает.
        """
        self.connection_string = self._resolve_connection_string(connection_string)
        self.connection: Any | None = None
        self.cursor: Any | None = None
        logger.info("%s.__init__ called", self.__class__.__name__)
        self.connect()

    def __enter__(self) -> "AbstractDatabase":
        """
        Возвращает объект БД при входе в контекстный менеджер.

        Returns:
            AbstractDatabase: Текущий экземпляр базы данных.
        """
        logger.info("%s.__enter__ called", self.__class__.__name__)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """
        Фиксирует или откатывает транзакцию и закрывает соединение.

        Args:
            exc_type: Тип исключения внутри блока with, если было.
            exc_val: Экземпляр исключения, если было.
            exc_tb: Трассировка исключения, если было.

        Returns:
            None: Метод ничего не возвращает.
        """
        logger.info("%s.__exit__ called", self.__class__.__name__)
        try:
            if exc_type is not None:
                self.rollback()
            else:
                self.commit()
        finally:
            self.disconnect()

    def _resolve_connection_string(self, raw_value: str) -> str:
        """
        Разрешает значение строки подключения из .env при необходимости.

        Args:
            raw_value: Исходная строка подключения или ссылка "env:VAR_NAME".

        Returns:
            str: Готовая строка подключения (путь к файлу или DSN).
        """
        if raw_value.startswith("env:"):
            env_name = raw_value.split("env:", maxsplit=1)[1]
            value = os.getenv(env_name)
            if not value:
                msg = f"Environment variable '{env_name}' is not set."
                logger.error(msg)
                raise ValueError(msg)
            return value
        return raw_value

    @property
    @abstractmethod
    def placeholder(self) -> str:
        """
        Токен-плейсхолдер для параметризованных запросов драйвера.

        Returns:
            str: Символ или шаблон плейсхолдера.
        """

    @abstractmethod
    def connect(self) -> None:
        """
        Подключается к базе данных и создает курсор.

        Returns:
            None: Метод ничего не возвращает.
        """

    @abstractmethod
    def disconnect(self) -> None:
        """
        Закрывает курсор и соединение.

        Returns:
            None: Метод ничего не возвращает.
        """

    @abstractmethod
    def commit(self) -> None:
        """
        Фиксирует текущую транзакцию.

        Returns:
            None: Метод ничего не возвращает.
        """

    @abstractmethod
    def rollback(self) -> None:
        """
        Откатывает текущую транзакцию.

        Returns:
            None: Метод ничего не возвращает.
        """

    @abstractmethod
    def execute(self, query: str, params: tuple = ()) -> Any:
        """
        Выполняет SQL-запрос.

        Args:
            query: SQL-запрос.
            params: Параметры для подстановки в запрос.

        Returns:
            Any: Курсор или объект результата, зависящий от драйвера.
        """

    @abstractmethod
    def executemany(self, query: str, params_list: list[tuple]) -> Any:
        """
        Выполняет SQL-запрос для набора параметров.

        Args:
            query: SQL-запрос.
            params_list: Список наборов параметров.

        Returns:
            Any: Курсор или объект результата, зависящий от драйвера.
        """

    @abstractmethod
    def executescript(self, script: str) -> Any:
        """
        Выполняет SQL-скрипт из нескольких выражений.

        Args:
            script: SQL-скрипт.

        Returns:
            Any: Курсор или объект результата, зависящий от драйвера.
        """

    @abstractmethod
    def _row_to_dict(self, row: Any) -> dict[str, Any]:
        """
        Преобразует строку результата в словарь.

        Args:
            row: Строка результата из драйвера БД.

        Returns:
            dict[str, Any]: Представление строки в виде словаря.
        """

    def _ensure_connected(self) -> None:
        """
        Проверяет, что соединение и курсор уже инициализированы.

        Returns:
            None: Метод ничего не возвращает.
        """
        if self.connection is None or self.cursor is None:
            msg = "Database is not connected."
            logger.error(msg)
            raise RuntimeError(msg)

    def create_table(self, table: str, columns: dict[str, str], if_not_exists: bool = True) -> None:
        """
        Создает таблицу с указанными столбцами.

        Args:
            table: Имя таблицы.
            columns: Словарь вида {имя_столбца: SQL-описание}.
            if_not_exists: Добавлять ли IF NOT EXISTS.

        Returns:
            None: Метод ничего не возвращает.
        """
        logger.info("%s.create_table called for '%s'", self.__class__.__name__, table)
        clause = "IF NOT EXISTS " if if_not_exists else ""
        columns_sql = ", ".join(f"{name} {definition}" for name, definition in columns.items())
        self.execute(f"CREATE TABLE {clause}{table} ({columns_sql})")
        self.commit()

    def drop_table(self, table: str, if_exists: bool = True) -> None:
        """
        Удаляет таблицу.

        Args:
            table: Имя таблицы.
            if_exists: Добавлять ли IF EXISTS.

        Returns:
            None: Метод ничего не возвращает.
        """
        logger.info("%s.drop_table called for '%s'", self.__class__.__name__, table)
        clause = "IF EXISTS " if if_exists else ""
        self.execute(f"DROP TABLE {clause}{table}")
        self.commit()

    def insert(self, table: str, data: dict[str, Any]) -> int:
        """
        Вставляет одну запись и возвращает идентификатор.

        Args:
            table: Имя таблицы.
            data: Словарь вида {имя_столбца: значение}.

        Returns:
            int: Идентификатор вставленной строки (если доступен).
        """
        logger.info("%s.insert called for '%s'", self.__class__.__name__, table)
        columns = list(data.keys())
        placeholders = ", ".join([self.placeholder] * len(columns))
        columns_sql = ", ".join(columns)
        values = tuple(data[col] for col in columns)
        query = f"INSERT INTO {table} ({columns_sql}) VALUES ({placeholders})"
        cur = self.execute(query, values)
        self.commit()
        return int(cur.lastrowid or 0)

    def insert_many(self, table: str, columns: list[str], rows: list[tuple]) -> int:
        """
        Вставляет несколько записей и возвращает число затронутых строк.

        Args:
            table: Имя таблицы.
            columns: Список столбцов для вставки.
            rows: Список кортежей значений.

        Returns:
            int: Количество затронутых строк.
        """
        logger.info("%s.insert_many called for '%s'", self.__class__.__name__, table)
        placeholders = ", ".join([self.placeholder] * len(columns))
        columns_sql = ", ".join(columns)
        query = f"INSERT INTO {table} ({columns_sql}) VALUES ({placeholders})"
        cur = self.executemany(query, rows)
        self.commit()
        return cur.rowcount

    def fetch_one(
        self,
        table: str,
        columns: str = "*",
        where: str = "",
        params: tuple = (),
    ) -> dict[str, Any] | None:
        """
        Возвращает одну запись по условию или None.

        Args:
            table: Имя таблицы.
            columns: Выбираемые столбцы.
            where: Условие WHERE без ключевого слова WHERE.
            params: Параметры условия.

        Returns:
            dict[str, Any] | None: Найденная запись или None.
        """
        logger.info("%s.fetch_one called for '%s'", self.__class__.__name__, table)
        query = f"SELECT {columns} FROM {table}"
        if where:
            query += f" WHERE {where}"
        query += " LIMIT 1"
        row = self.execute(query, params).fetchone()
        return self._row_to_dict(row) if row is not None else None

    def fetch_all(
        self,
        table: str,
        columns: str = "*",
        where: str = "",
        params: tuple = (),
        order_by: str = "",
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Возвращает список записей по условию выборки.

        Args:
            table: Имя таблицы.
            columns: Выбираемые столбцы.
            where: Условие WHERE без ключевого слова WHERE.
            params: Параметры условия.
            order_by: Выражение сортировки.
            limit: Ограничение количества строк.
            offset: Смещение выборки.

        Returns:
            list[dict[str, Any]]: Список записей.
        """
        logger.info("%s.fetch_all called for '%s'", self.__class__.__name__, table)
        query = f"SELECT {columns} FROM {table}"
        if where:
            query += f" WHERE {where}"
        if order_by:
            query += f" ORDER BY {order_by}"
        if limit is not None:
            query += f" LIMIT {limit}"
        if offset is not None:
            query += f" OFFSET {offset}"
        rows = self.execute(query, params).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def update(self, table: str, data: dict[str, Any], where: str, params: tuple = ()) -> int:
        """
        Обновляет записи по условию и возвращает количество обновленных строк.

        Args:
            table: Имя таблицы.
            data: Словарь вида {имя_столбца: новое_значение}.
            where: Условие WHERE без ключевого слова WHERE.
            params: Параметры для условия.

        Returns:
            int: Количество обновленных строк.
        """
        logger.info("%s.update called for '%s'", self.__class__.__name__, table)
        set_clause = ", ".join(f"{col} = {self.placeholder}" for col in data.keys())
        values = tuple(data.values()) + params
        query = f"UPDATE {table} SET {set_clause} WHERE {where}"
        cur = self.execute(query, values)
        self.commit()
        return cur.rowcount

    def delete(self, table: str, where: str, params: tuple = ()) -> int:
        """
        Удаляет записи по условию и возвращает количество удаленных строк.

        Args:
            table: Имя таблицы.
            where: Условие WHERE без ключевого слова WHERE.
            params: Параметры для условия.

        Returns:
            int: Количество удаленных строк.
        """
        logger.info("%s.delete called for '%s'", self.__class__.__name__, table)
        query = f"DELETE FROM {table} WHERE {where}"
        cur = self.execute(query, params)
        self.commit()
        return cur.rowcount

    def count(self, table: str, where: str = "", params: tuple = ()) -> int:
        """
        Возвращает количество записей в таблице с учетом условия.

        Args:
            table: Имя таблицы.
            where: Условие WHERE без ключевого слова WHERE.
            params: Параметры для условия.

        Returns:
            int: Количество записей.
        """
        logger.info("%s.count called for '%s'", self.__class__.__name__, table)
        query = f"SELECT COUNT(*) AS total FROM {table}"
        if where:
            query += f" WHERE {where}"
        row = self.execute(query, params).fetchone()
        return int(self._row_to_dict(row)["total"])

    def exists(self, table: str, where: str, params: tuple = ()) -> bool:
        """
        Проверяет, существует ли хотя бы одна запись по условию.

        Args:
            table: Имя таблицы.
            where: Условие WHERE без ключевого слова WHERE.
            params: Параметры для условия.

        Returns:
            bool: True, если запись существует, иначе False.
        """
        logger.info("%s.exists called for '%s'", self.__class__.__name__, table)
        return self.count(table, where, params) > 0

    @abstractmethod
    def get_tables(self) -> list[str]:
        """
        Возвращает имена всех таблиц.

        Returns:
            list[str]: Список имен таблиц.
        """

    @abstractmethod
    def get_table_info(self, table: str) -> list[dict[str, Any]]:
        """
        Возвращает информацию о столбцах таблицы.

        Args:
            table: Имя таблицы.

        Returns:
            list[dict[str, Any]]: Описание столбцов таблицы.
        """

    @abstractmethod
    def table_exists(self, table: str) -> bool:
        """
        Проверяет существование таблицы.

        Args:
            table: Имя таблицы.

        Returns:
            bool: True, если таблица существует, иначе False.
        """
