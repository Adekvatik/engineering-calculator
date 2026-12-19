"""Работа с базой SQLite: две связанные таблицы categories и calculations."""

import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from calculator import calculate

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE CHECK (length(trim(name)) > 0)
);
CREATE TABLE IF NOT EXISTS calculations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    title       TEXT NOT NULL CHECK (length(trim(title)) > 0),
    expression  TEXT NOT NULL,
    decimals    INTEGER NOT NULL CHECK (decimals BETWEEN 0 AND 10),
    degrees     INTEGER NOT NULL CHECK (degrees IN (0, 1)),
    result      REAL NOT NULL,
    calc_date   TEXT NOT NULL,
    note        TEXT NOT NULL DEFAULT ''
);
"""


def db_path():
    """CALC_DB позволяет запустить приложение с отдельной тестовой базой."""
    return os.environ.get("CALC_DB") or str(Path(__file__).with_name("calculator.db"))


@contextmanager
def connect():
    """Открывает соединение: commit при успехе, rollback при ошибке, затем close."""
    connection = sqlite3.connect(db_path())
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    # Встроенный LIKE не сравнивает русские буквы без учёта регистра
    connection.create_function("fold", 1, str.casefold)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def create_tables():
    """Создаёт таблицы. Уже сохранённые данные не меняются."""
    with connect() as db:
        db.executescript(SCHEMA)


def list_categories():
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT id, name FROM categories ORDER BY name")]


def add_category(name):
    name = name.strip()
    if not name:
        raise ValueError("Название категории не может быть пустым")
    with connect() as db:
        if db.execute("SELECT 1 FROM categories WHERE fold(name) = ?", (name.casefold(),)).fetchone():
            raise ValueError("Такая категория уже есть")
        return db.execute("INSERT INTO categories (name) VALUES (?)", (name,)).lastrowid


def _prepare(db, category_id, title, expression, decimals, degrees, calc_date, note):
    """Проверяет поля и возвращает значения для записи."""
    title, expression = title.strip(), expression.strip()
    if not title:
        raise ValueError("Название расчёта не может быть пустым")
    if not isinstance(decimals, int) or not 0 <= decimals <= 10:
        raise ValueError("Знаков после запятой: целое число от 0 до 10")
    if not isinstance(calc_date, date):
        raise ValueError("Укажите правильную дату")
    if not db.execute("SELECT 1 FROM categories WHERE id = ?", (category_id,)).fetchone():
        raise ValueError("Выбранной категории не существует")
    result = round(calculate(expression, degrees), decimals)
    return (category_id, title, expression, decimals, int(degrees), result, calc_date.isoformat(), note.strip())


def add_calculation(category_id, title, expression, decimals, degrees, calc_date, note=""):
    with connect() as db:
        values = _prepare(db, category_id, title, expression, decimals, degrees, calc_date, note)
        return db.execute(
            "INSERT INTO calculations "
            "(category_id, title, expression, decimals, degrees, result, calc_date, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            values,
        ).lastrowid


def update_calculation(record_id, category_id, title, expression, decimals, degrees, calc_date, note=""):
    with connect() as db:
        values = _prepare(db, category_id, title, expression, decimals, degrees, calc_date, note)
        cursor = db.execute(
            "UPDATE calculations SET category_id = ?, title = ?, expression = ?, decimals = ?, "
            "degrees = ?, result = ?, calc_date = ?, note = ? WHERE id = ?",
            (*values, record_id),
        )
        if cursor.rowcount != 1:
            raise ValueError("Запись не найдена")


def delete_calculation(record_id):
    with connect() as db:
        if db.execute("DELETE FROM calculations WHERE id = ?", (record_id,)).rowcount != 1:
            raise ValueError("Запись не найдена")


def find_calculations(search="", category_id=None, date_from=None, date_to=None):
    """Поиск по тексту и два фильтра (категория и период), работающие вместе."""
    sql = (
        "SELECT c.*, k.name AS category FROM calculations AS c "
        "JOIN categories AS k ON k.id = c.category_id WHERE 1 = 1"
    )
    params = []
    text = search.strip().casefold()
    if text:
        sql += " AND (instr(fold(c.title), ?) OR instr(fold(c.expression), ?) OR instr(fold(c.note), ?))"
        params += [text, text, text]
    if category_id is not None:
        sql += " AND c.category_id = ?"
        params.append(category_id)
    if date_from:
        sql += " AND c.calc_date >= ?"
        params.append(date_from.isoformat())
    if date_to:
        sql += " AND c.calc_date <= ?"
        params.append(date_to.isoformat())
    sql += " ORDER BY c.calc_date DESC, c.id DESC"
    with connect() as db:
        return [dict(row) for row in db.execute(sql, params)]
