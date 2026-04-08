"""Скрипт ДЗ: агрегированный отчет users/orders для PostgreSQL."""

from __future__ import annotations

from psycopg2 import Error as PsycopgError

from unidb import PostgreSQLDatabase


def format_total(value: object) -> str:
    """Форматирует агрегированное число в денежный вид."""
    if value is None:
        return "0.00"
    return f"{float(value):.2f}"


def main() -> None:
    try:
        with PostgreSQLDatabase("") as db:
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                  id   SERIAL PRIMARY KEY,
                  name TEXT NOT NULL,
                  age  INT CHECK (age >= 0)
                )
                """
            )
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS orders (
                  id         SERIAL PRIMARY KEY,
                  user_id    INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                  amount     NUMERIC(10,2) NOT NULL,
                  created_at TIMESTAMP DEFAULT NOW()
                )
                """
            )
            db.commit()

            # Чтобы скрипт давал одинаковый результат при повторных запусках.
            db.execute("DELETE FROM orders")
            db.execute("DELETE FROM users")
            db.commit()

            anna_id = db.insert("users", {"name": "Anna", "age": 28})
            boris_id = db.insert("users", {"name": "Boris", "age": 35})
            ivan_id = db.insert("users", {"name": "Ivan", "age": 22})

            db.insert_many(
                "orders",
                ["user_id", "amount"],
                [
                    (anna_id, 1250.00),
                    (boris_id, 300.50),
                    (anna_id, 199.99),
                ],
            )

            report_rows = db.execute(
                """
                SELECT
                    u.name,
                    COALESCE(SUM(o.amount), 0) AS total_amount
                FROM users u
                LEFT JOIN orders o ON o.user_id = u.id
                GROUP BY u.id, u.name
                ORDER BY total_amount DESC
                """
            ).fetchall()

            print("Сумма заказов по пользователям:")
            for row in report_rows:
                print(f"{row['name']} — {format_total(row['total_amount'])}")

            # Переменная нужна только для явного выполнения условия ">=3 пользователей".
            _ = ivan_id

    except PsycopgError as exc:
        print(f"Ошибка PostgreSQL: {exc}")


if __name__ == "__main__":
    main()
