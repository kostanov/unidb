"""Пример использования SQLiteDatabase из пакета unidb."""

from __future__ import annotations

from unidb import SQLiteDatabase


def main() -> None:
    # При пустой строке берется SQLITE_DB_PATH из .env.
    with SQLiteDatabase("") as db:
        db.create_table(
            "users",
            {
                "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
                "name": "TEXT NOT NULL",
                "email": "TEXT UNIQUE NOT NULL",
            },
        )

        user_id = db.insert("users", {"name": "Alice", "email": "alice@example.com"})
        print(f"Inserted id: {user_id}")

        inserted = db.fetch_one("users", where="id = ?", params=(user_id,))
        print("fetch_one:", inserted)

        db.insert_many(
            "users",
            ["name", "email"],
            [
                ("Bob", "bob@example.com"),
                ("Carol", "carol@example.com"),
            ],
        )

        all_users = db.fetch_all("users", order_by="id ASC")
        print("fetch_all:", all_users)

        updated_rows = db.update(
            "users",
            {"name": "Alice Cooper"},
            where="id = ?",
            params=(user_id,),
        )
        print(f"Updated rows: {updated_rows}")

        exists = db.exists("users", where="email = ?", params=("bob@example.com",))
        print(f"Bob exists: {exists}")

        total = db.count("users")
        print(f"Total users: {total}")

        deleted_rows = db.delete("users", where="email = ?", params=("carol@example.com",))
        print(f"Deleted rows: {deleted_rows}")

        print("Tables:", db.get_tables())
        print("users info:", db.get_table_info("users"))


if __name__ == "__main__":
    main()
