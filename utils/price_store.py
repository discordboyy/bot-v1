import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STORE_PATH = Path(os.getenv("PRICE_STORE_PATH", BASE_DIR / "data" / "prices.json"))


def _load() -> dict:
    try:
        return json.loads(STORE_PATH.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save(data: dict) -> None:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = STORE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    os.replace(tmp, STORE_PATH)  # атомарная запись


def update_and_compare(key: str, price: float, date: str):
    """Возвращает % изменения к предыдущему дню курса или None, если сравнивать не с чем."""
    data = _load()
    e = data.get(key)

    if e is None:
        data[key] = {"price": price, "date": date}
        _save(data)
        return None

    if e["date"] != date:  # вышел новый день курса, сдвигаем базу
        e = {"price": price, "date": date,
             "prev_price": e["price"], "prev_date": e["date"]}
        data[key] = e
        _save(data)

    prev = e.get("prev_price")
    if not prev:
        return None
    return (price - prev) / prev * 100

def get_change(key: str, price: float, date: str):
    """Только чтение: % изменения к предыдущему сохранённому значению, файл не меняется."""
    e = _load().get(key)
    if not e:
        return None
    base = e["price"] if e["date"] != date else e.get("prev_price")
    if not base:
        return None
    return (price - base) / base * 100
