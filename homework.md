Напиши main.py, который должен:

1. Создать таблицы пользователей и заказов:

CREATE TABLE IF NOT EXISTS users (
  id   SERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  age  INT CHECK (age >= 0)
);

CREATE TABLE IF NOT EXISTS orders (
  id         SERIAL PRIMARY KEY,
  user_id    INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  amount     NUMERIC(10,2) NOT NULL,
  created_at TIMESTAMP DEFAULT NOW()
);

2. Добавить через код ≥3 пользователей и ≥2 заказов (у разных пользователей)

3. Сделать агрегирующий запрос: сумма заказов по каждому пользователю.
    Показать всех пользователей, даже без заказов (LEFT JOIN), отсортировать по сумме по убыванию.

4. Вывести результат в консоль в читабельном виде (например, Имя — 1250.00).

5. Обработать исключения (подсказка: psycopg2.Error) и гарантированно закрыть соединение.
