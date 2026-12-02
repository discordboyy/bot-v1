
import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

STORE_PATH = Path(
    os.getenv("PRICE_STORE_PATH", str(BASE_DIR / "data" / "prices.json"))
)


def _load() -> dict:
    try:
        return json.loads(STORE_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save(data: dict) -> None:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)

    tmp = STORE_PATH.with_suffix(".tmp")

    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    os.replace(tmp, STORE_PATH)


def update_and_compare(key: str, price: float, date: str):
    """
    Обновляет цену только при переходе на новую дату.
    Возвращает изменение относительно предыдущего дня.
    """

    data = _load()
    entry = data.get(key)

    if entry is None:
        data[key] = {
            "price": price,
            "date": date
        }
        _save(data)
        return None

    saved_date = entry["date"]

    # Не позволяем старым данным откатить базу.
    if date < saved_date:
        return None

    # Новая дата курса.
    if date > saved_date:
        entry = {
            "price": price,
            "date": date,
            "prev_price": entry["price"],
            "prev_date": saved_date
        }

        data[key] = entry
        _save(data)

    previous_price = entry.get("prev_price")

    if previous_price is None or previous_price <= 0:
        return None

    return (price - previous_price) / previous_price * 100


def get_change(key: str, price: float, date: str):
    """
    Только чтение.
    Ничего не записывает в prices.json.
    """

    entry = _load().get(key)

    if not entry:
        return None

    if entry["date"] == date:
        base = entry.get("prev_price")
    elif date > entry["date"]:
        base = entry["price"]
    else:
        return None

    if base is None or base <= 0:
        return None

    return (price - base) / base * 100
