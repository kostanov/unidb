"""Пример использования PostgreSQLDatabase из пакета unidb."""

from __future__ import annotations

from unidb import PostgreSQLDatabase

TABLE_NAME = "users_example"

def main() -> None:
    # При пустой строке берется POSTGRES_DSN из .env.
    with PostgreSQLDatabase("") as db:
        # Чтобы пример стабильно работал при повторных запусках.
        db.drop_table(TABLE_NAME, if_exists=True)
        db.create_table(
            TABLE_NAME,
            {
                "id": "SERIAL PRIMARY KEY",
                "name": "VARCHAR(255) NOT NULL",
                "email": "VARCHAR(255) UNIQUE NOT NULL",
            },
        )

        user_id = db.insert(TABLE_NAME, {"name": "Alice", "email": "alice@example.com"})
        print(f"Inserted id: {user_id}")

        inserted = db.fetch_one(TABLE_NAME, where="id = %s", params=(user_id,))
        print("fetch_one:", inserted)

        db.insert_many(
            TABLE_NAME,
            ["name", "email"],
            [
                ("Bob", "bob@example.com"),
                ("Carol", "carol@example.com"),
            ],
        )

        all_users = db.fetch_all(TABLE_NAME, order_by="id ASC")
        print("fetch_all:", all_users)

        updated_rows = db.update(
            TABLE_NAME,
            {"name": "Alice Cooper"},
            where="id = %s",
            params=(user_id,),
        )
        print(f"Updated rows: {updated_rows}")

        exists = db.exists(TABLE_NAME, where="email = %s", params=("bob@example.com",))
        print(f"Bob exists: {exists}")

        total = db.count(TABLE_NAME)
        print(f"Total users: {total}")

        deleted_rows = db.delete(TABLE_NAME, where="email = %s", params=("carol@example.com",))
        print(f"Deleted rows: {deleted_rows}")

        print("Tables:", db.get_tables())
        print("users info:", db.get_table_info(TABLE_NAME))


if __name__ == "__main__":
    main()
