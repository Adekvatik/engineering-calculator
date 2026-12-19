"""Тесты T1–T8. Запуск: python -m unittest -v. Основная база не затрагивается."""

import os
import tempfile
import unittest
from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

import database
import setup_demo
from statistics_data import count_by_category, summary

APP = str(Path(__file__).with_name("app.py"))


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        os.environ["CALC_DB"] = os.path.join(self.folder.name, "test.db")
        database.create_tables()

    def tearDown(self):
        del os.environ["CALC_DB"]
        self.folder.cleanup()

    def sample(self):
        """Две категории и два расчёта с известными результатами 4 и 10."""
        a = database.add_category("Алгебра")
        g = database.add_category("Геометрия")
        first = database.add_calculation(a, "Сумма", "2+2", 2, True, date(2026, 11, 1))
        second = database.add_calculation(g, "Периметр", "2×(2+3)", 2, True, date(2026, 12, 1))
        return a, g, first, second

    def test_t1_add_and_view(self):
        a, *_ = self.sample()
        new = database.add_calculation(a, "Синус", "sin(30)", 4, True, date(2026, 12, 2))
        records = database.find_calculations()
        self.assertEqual(len(records), 3)
        saved = next(r for r in records if r["id"] == new)
        self.assertEqual((saved["result"], saved["category"]), (0.5, "Алгебра"))

    def test_t2_edit(self):
        a, _, first, second = self.sample()
        before = [r for r in database.find_calculations() if r["id"] == second]
        database.update_calculation(first, a, "Произведение", "3×3", 2, True, date(2026, 11, 2))
        records = {r["id"]: r for r in database.find_calculations()}
        self.assertEqual(records[first]["result"], 9)
        self.assertEqual([records[second]], before)

    def test_t3_delete_needs_confirmation(self):
        *_, first, second = self.sample()
        app = AppTest.from_file(APP, default_timeout=30).run()
        selected = app.selectbox(key="selected").value
        app.button(key="delete").click().run()
        self.assertEqual(len(database.find_calculations()), 2)
        app.checkbox(key=f"confirm{selected}").check()
        app.button(key="delete").click().run()
        self.assertEqual([r["id"] for r in database.find_calculations()], [first + second - selected])

    def test_t4_search_and_filters(self):
        a, g, first, second = self.sample()

        def ids(**kwargs):
            return [r["id"] for r in database.find_calculations(**kwargs)]

        self.assertEqual(ids(search="ПЕРИМЕТР"), [second])
        self.assertEqual(ids(category_id=a), [first])
        self.assertEqual(ids(date_from=date(2026, 11, 15), date_to=date(2026, 12, 31)), [second])
        self.assertEqual(ids(category_id=g, date_from=date(2026, 11, 15)), [second])
        self.assertEqual(ids(category_id=a, date_from=date(2026, 11, 15)), [])
        self.assertEqual(ids(search="нет такого"), [])

    def test_t5_invalid_input(self):
        a, *_ = self.sample()
        good = dict(category_id=a, title="x", expression="1", decimals=2,
                    degrees=True, calc_date=date(2026, 12, 1))
        bad = [{"title": "   "}, {"expression": " "}, {"expression": "1÷0"}, {"expression": "2+"},
               {"expression": "__import__('os')"}, {"decimals": -1}, {"calc_date": "31.02.2026"},
               {"category_id": 999}]
        for change in bad:
            with self.subTest(change=change), self.assertRaises(ValueError):
                database.add_calculation(**{**good, **change})
        with self.assertRaises(ValueError):
            database.add_category("  ")
        self.assertEqual(len(database.find_calculations()), 2)

    def test_t6_statistics(self):
        self.sample()
        records = database.find_calculations()
        # Результаты 4 и 10: количество 2, среднее (4+10)/2 = 7, наибольший 10
        self.assertEqual(summary(records), {"count": 2, "average": "7", "maximum": "10"})
        self.assertEqual(count_by_category(records), {"Алгебра": 1, "Геометрия": 1})

    def test_t7_rerun_and_persistence(self):
        database.add_category("Алгебра")
        app = AppTest.from_file(APP, default_timeout=30).run()
        app.text_input(key="add_title").input("Один раз")
        app.text_input(key="add_expression").input("6×7")
        next(b for b in app.button if b.label == "Добавить расчёт").click().run()
        app.text_input(key="search").input("раз").run()
        app.text_input(key="search").input("").run()
        restarted = AppTest.from_file(APP, default_timeout=30).run()
        self.assertFalse(restarted.exception)
        self.assertEqual([r["result"] for r in database.find_calculations()], [42])

    def test_t8_empty_database(self):
        app = AppTest.from_file(APP, default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertEqual([m.value for m in app.metric], ["0", "N/A", "N/A"])
        category = database.add_category("Алгебра")
        database.add_calculation(category, "Первый", "1+1", 0, True, date(2026, 12, 1))
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "1")

    def test_demo_data_is_not_duplicated(self):
        setup_demo.main()
        setup_demo.main()
        self.assertEqual(len(database.find_calculations()), 15)

    def test_keypad(self):
        app = AppTest.from_file(APP, default_timeout=30).run()
        for label in ["sin", "3", "0", ")", "="]:
            app.button(key=f"key_{label}").click().run()
        self.assertEqual(app.success[0].value, "sin(30) = 0.5")


if __name__ == "__main__":
    unittest.main()
