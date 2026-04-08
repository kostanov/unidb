# Проект `unidb`: SQLite3 и PostgreSQL

В проекте реализован учебный пакет `unidb` для унифицированной работы с двумя СУБД:

- `SQLite3` (через стандартный `sqlite3`);
- `PostgreSQL` (через `psycopg2`).

Также добавлены примеры использования и отдельный скрипт `main.py` для выполнения задания с таблицами пользователей и заказов.

## Что сделано

- Создан пакет `unidb` с абстракциями и общим CRUD API.
- Реализованы адаптеры для SQLite3 и PostgreSQL на основе абстрактного класса.
- Добавена загрузка параметров подключения из `.env` через `python-dotenv`.
- Добавлено логгирование вызовов методов и ошибок во всех классах базы данных.
- Добавлены примеры запуска:
  - `sqlite_example.py`
  - `postresql_example.py`
- Реализован `main.py` по условиям задания из `homework.md`.
- Переведены комментарии/докстринги на русский.
- Для классов и методов в `unidb` добавлены подробные докстринги с `Args` и `Returns`.

## Структура проекта

- `unidb/abstract.py`  
  Абстрактные интерфейсы и общая реализация CRUD-операций:
  - подключение/отключение;
  - транзакции (`commit`, `rollback`);
  - базовые SQL-методы (`execute`, `executemany`, `executescript`);
  - CRUD (`insert`, `fetch_one`, `fetch_all`, `update`, `delete`, `count`, `exists`);
  - операции со схемой (`create_table`, `drop_table`, `get_tables`, `get_table_info`, `table_exists`).

- `unidb/sqlite_db.py`  
  Реализация для SQLite:
  - плейсхолдер `?`;
  - строка подключения как путь к файлу БД;
  - если строка пустая — берется `SQLITE_DB_PATH` из `.env`.

- `unidb/postgres_db.py`  
  Реализация для PostgreSQL:
  - плейсхолдер `%s`;
  - курсор `RealDictCursor`;
  - строка подключения как DSN;
  - если строка пустая — берется `POSTGRES_DSN` из `.env`.

- `unidb/__init__.py`  
  Публичные экспорты:
  - `AbstractCursor`
  - `AbstractDatabase`
  - `SQLiteDatabase`
  - `PostgreSQLDatabase`

- `sqlite_example.py`  
  Пример CRUD для SQLite.

- `postresql_example.py`  
  Пример CRUD для PostgreSQL.  
  Скрипт сделан идемпотентным (перед запуском удаляет тестовую таблицу), поэтому стабильно запускается много раз подряд.

- `main.py`  
  Скрипт по заданию:
  - создает таблицы `users` и `orders`;
  - добавляет пользователей и заказы;
  - выполняет агрегирующий `LEFT JOIN` (сумма заказов по пользователям);
  - выводит результат в читабельном виде;
  - обрабатывает `psycopg2.Error`;
  - гарантированно закрывает соединение через контекстный менеджер.

## Переменные окружения

Используется файл `.env` (пример — `.env.example`):

```env
SQLITE_DB_PATH=./example.sqlite3
POSTGRES_DSN=postgresql://postgres:postgres@localhost:5432/postgres
```

## Установка зависимостей

В `pyproject.toml` используются:

- `psycopg2-binary`
- `python-dotenv`

## Запуск примеров

1. Создать `.env` из шаблона:

```bash
cp .env.example .env
```

2. Запуск SQLite-примера:

```bash
python sqlite_example.py
```

3. Запуск PostgreSQL-примера:

```bash
python postresql_example.py
```

4. Запуск скрипта по заданию:

```bash
python main.py
```

## Особенности реализации

- Соединение устанавливается при создании объекта БД.
- Классы БД поддерживают контекстный менеджер (`with ... as db`):
  - при успешном завершении — `commit`;
  - при исключении — `rollback`;
  - в обоих случаях — `disconnect`.
- Вызовы методов и ошибки логируются через `logging`.
- В проекте сохранено имя файла `postresql_example.py` в соответствии с текущей структурой.
