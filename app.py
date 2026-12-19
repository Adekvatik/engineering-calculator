"""Интерфейс Streamlit. Запуск: streamlit run app.py"""

import sqlite3
from datetime import date

import pandas as pd
import streamlit as st

import database
from calculator import calculate
from statistics_data import count_by_category, summary

# Ряды кнопок: (надпись, что добавляется в выражение)
KEYPAD = [
    [("sin", "sin("), ("cos", "cos("), ("tan", "tan("), ("π", "π"), ("e", "e")],
    [("asin", "asin("), ("acos", "acos("), ("atan", "atan("), ("ln", "ln("), ("log", "log(")],
    [("x²", "^2"), ("xʸ", "^"), ("√", "√("), ("1/x", "^(-1)"), ("n!", "fact(")],
    [("(", "("), (")", ")"), ("⌫", "back"), ("AC", "clear"), ("÷", "÷")],
    [("7", "7"), ("8", "8"), ("9", "9"), ("×", "×"), ("10ˣ", "10^")],
    [("4", "4"), ("5", "5"), ("6", "6"), ("−", "−"), ("eˣ", "e^")],
    [("1", "1"), ("2", "2"), ("3", "3"), ("+", "+"), (".", ".")],
    [("0", "0"), ("=", "equals")],
]


def notify(message, ok=True):
    st.session_state.message = (ok, message)


def run_write(action, success):
    """Выполняет запись в базу и пишет релузьтат."""
    try:
        action()
    except ValueError as error:
        notify(str(error), ok=False)
    except sqlite3.Error:
        notify("Ошибка базы данных, изменения не сохранены", ok=False)
    else:
        notify(success)


def press(value):
    """Обработчик кнопок калькулятора."""
    expression = st.session_state.get("expression", "")
    st.session_state.answer = None
    if value == "clear":
        expression = ""
    elif value == "back":
        expression = expression[:-1]
    elif value == "equals":
        try:
            result = calculate(expression, st.session_state.angle == "Градусы")
            st.session_state.answer = (True, f"{expression} = {result:.12g}")
        except ValueError as error:
            st.session_state.answer = (False, str(error))
    else:
        expression += value
    st.session_state.expression = expression


def calculator_tab():
    st.radio("Углы", ["Градусы", "Радианы"], key="angle", horizontal=True)
    st.text_input("Выражение", key="expression", placeholder="sin(30) + √(16)")
    if st.session_state.get("answer"):
        ok, text = st.session_state.answer
        (st.success if ok else st.error)(text)
    for row in KEYPAD:
        with st.container(horizontal=True, gap="xsmall"):
            for label, value in row:
                st.button(label, key=f"key_{label}", on_click=press, args=(value,), width=58)


def record_fields(prefix, categories, record=None):
    """Поля формы, общие для добавления и изменения."""
    names = {item["id"]: item["name"] for item in categories}
    ids = list(names)
    return {
        "category_id": st.selectbox(
            "Категория", ids, format_func=names.get, key=f"{prefix}_category",
            index=ids.index(record["category_id"]) if record else 0,
        ),
        "title": st.text_input("Название расчёта", record["title"] if record else "", key=f"{prefix}_title"),
        "expression": st.text_input(
            "Выражение", record["expression"] if record else "", key=f"{prefix}_expression"
        ),
        "decimals": st.number_input(
            "Знаков после запятой (0–10)", min_value=0, max_value=10, step=1,
            value=record["decimals"] if record else 4, key=f"{prefix}_decimals",
        ),
        "degrees": st.checkbox(
            "Углы в градусах", bool(record["degrees"]) if record else True, key=f"{prefix}_degrees"
        ),
        "calc_date": st.date_input(
            "Дата", date.fromisoformat(record["calc_date"]) if record else date.today(),
            key=f"{prefix}_date",
        ),
        "note": st.text_input("Заметка", record["note"] if record else "", key=f"{prefix}_note"),
    }


def form_values(prefix):
    keys = ["category", "title", "expression", "decimals", "degrees", "date", "note"]
    names = ["category_id", "title", "expression", "decimals", "degrees", "calc_date", "note"]
    return {name: st.session_state[f"{prefix}_{key}"] for name, key in zip(names, keys)}


def on_add():
    run_write(lambda: database.add_calculation(**form_values("add")), "Расчёт добавлен")


def on_edit(record_id):
    run_write(
        lambda: database.update_calculation(record_id, **form_values(f"edit{record_id}")),
        "Расчёт изменён",
    )


def on_delete(record_id):
    if not st.session_state.get(f"confirm{record_id}"):
        notify("Сначала подтвердите удаление галочкой", ok=False)
        return
    run_write(lambda: database.delete_calculation(record_id), "Расчёт удалён")


def on_add_category():
    run_write(lambda: database.add_category(st.session_state.new_category), "Категория добавлена")


def filters(categories):
    names = {item["id"]: item["name"] for item in categories}
    search = st.text_input("Поиск по названию, выражению или заметке", key="search")
    category_id = st.selectbox(
        "Фильтр по категории", [None, *names], key="filter_category",
        format_func=lambda item: "Все категории" if item is None else names[item],
    )
    left, right = st.columns(2)
    date_from = left.date_input("Дата с", value=None, key="date_from")
    date_to = right.date_input("Дата по", value=None, key="date_to")
    if date_from and date_to and date_from > date_to:
        st.error("Начальная дата позже конечной")
        return []
    return database.find_calculations(search, category_id, date_from, date_to)


def records_tab(categories):
    records = filters(categories)
    if not records:
        st.info("Ничего не найдено")
        return records
    table = pd.DataFrame(records)[["id", "category", "title", "expression", "result", "calc_date", "note"]]
    table.columns = ["ID", "Категория", "Название", "Выражение", "Результат", "Дата", "Заметка"]
    st.dataframe(table, hide_index=True)

    st.subheader("Изменить или удалить")
    by_id = {record["id"]: record for record in records}
    record_id = st.selectbox(
        "Запись", list(by_id), key="selected",
        format_func=lambda item: f"{item}. {by_id[item]['title']}",
    )
    with st.form(f"edit_form{record_id}"):
        record_fields(f"edit{record_id}", categories, by_id[record_id])
        st.form_submit_button("Сохранить изменения", on_click=on_edit, args=(record_id,))
    st.checkbox(f"Да, удалить запись {record_id}", key=f"confirm{record_id}")
    st.button("Удалить", key="delete", on_click=on_delete, args=(record_id,))
    return records


def add_tab(categories):
    if categories:
        with st.form("add_form"):
            record_fields("add", categories)
            st.form_submit_button("Добавить расчёт", on_click=on_add)
    else:
        st.info("Сначала добавьте категорию")
    with st.form("category_form", clear_on_submit=True):
        st.text_input("Новая категория", key="new_category")
        st.form_submit_button("Добавить категорию", on_click=on_add_category)


def statistics_tab(records):
    st.caption("Сводка и график показывают текущие результаты поиска и фильтров (вкладка «Записи»).")
    values = summary(records)
    first, second, third = st.columns(3)
    first.metric("Расчётов, шт.", values["count"])
    second.metric("Средний результат", values["average"])
    third.metric("Наибольший результат", values["maximum"])
    counts = count_by_category(records)
    if counts:
        chart = pd.DataFrame({"Категория": list(counts), "Расчётов": list(counts.values())})
        st.bar_chart(chart, x="Категория", y="Расчётов")
    else:
        st.info("Нет данных для графика")


def main():
    st.set_page_config(page_title="Инженерный калькулятор", page_icon="🧮")
    database.create_tables()
    st.title("Инженерный калькулятор")
    # Место под сообщение есть всегда, иначе при его исчезновении вкладки сбрасываются
    message_area = st.empty()
    if "message" in st.session_state:
        ok, text = st.session_state.pop("message")
        (message_area.success if ok else message_area.error)(text)

    categories = database.list_categories()
    calc, records_view, add_view, stats = st.tabs(["Калькулятор", "Записи", "Добавить", "Статистика"])
    with calc:
        calculator_tab()
    with records_view:
        records = records_tab(categories)
    with add_view:
        add_tab(categories)
    with stats:
        statistics_tab(records)


main()
