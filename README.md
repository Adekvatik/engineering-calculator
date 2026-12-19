# Инженерный калькулятор (Python, Streamlit, SQLite)

Калькулятор с функциями sin, cos, tan, ln, log, корнем, степенями и факториалом.
Расчёты сохраняются по категориям; есть поиск, фильтры, сводка и график.

## Установка и запуск (PowerShell)

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```
```powershell
.venv\Scripts\python setup_demo.py
```
```powershell
.venv\Scripts\python -m streamlit run app.py
```

`setup_demo.py` создаёт демонстрационные данные (4 категории, 15 расчётов). Если данные уже есть, он ничего не добавляет.

## Файлы

| Файл | Назначение |
|---|---|
| `app.py` | интерфейс |
| `calculator.py` | вычисления |
| `database.py` | таблицы и запросы |
| `statistics_data.py` | сводка и данные графика |
| `setup_demo.py` | демонстрационные данные |
| `test_app.py` | тесты T1–T8 (`python -m unittest -v`) |

## База данных `calculator.db`

- `categories`: `id` (первичный ключ), `name` (обязательное, уникальное).
- `calculations`: `id` (первичный ключ), `category_id` (внешний ключ на `categories.id`), `title`, `expression`, `decimals` (0–10), `degrees` (0 или 1), `result`, `calc_date`, `note`.

Связь: в одной категории может быть много расчётов.

## Телефон (Android)

Запустите приложение на компьютере и откройте на телефоне в той же сети Wi-Fi адрес `Network URL`, который покажет Streamlit. В меню Chrome выберите «Добавить на главный экран».
