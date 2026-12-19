"""Обработка данных для сводки и графика."""


def summary(records):
    """Три показателя по списку записей. Для пустого списка: 0 и N/A."""
    if not records:
        return {"count": 0, "average": "N/A", "maximum": "N/A"}
    results = [record["result"] for record in records]
    return {
        "count": len(records),
        "average": f"{sum(results) / len(results):.6g}",
        "maximum": f"{max(results):.6g}",
    }


def count_by_category(records):
    """Сколько расчётов в каждой категории (данные для графика)."""
    counts = {}
    for record in records:
        counts[record["category"]] = counts.get(record["category"], 0) + 1
    return counts
