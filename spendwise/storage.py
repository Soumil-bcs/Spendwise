import csv
import datetime
import json
from dataclasses import asdict, fields
from pathlib import Path

from spendwise.models import Expense


class CorruptFileError(Exception):
    pass


def load_expenses(path: Path) -> list[Expense]:
    if not path.exists():
        return []
    try:
        with open(path) as f:
            data = json.load(f)
            if not isinstance(data, list):
                raise TypeError("Not a list")
            return [Expense(**item) for item in data]
    except (json.JSONDecodeError, TypeError):
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = path.with_name(f"{path.stem}-{stamp}.json.bak")
        path.replace(backup)
        raise CorruptFileError(backup)


def export_csv(expenses: list[Expense], path: Path) -> None:
    fieldnames = [field.name for field in fields(Expense)]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows([asdict(expense) for expense in expenses])


def save_expenses(expenses: list[Expense], path: Path = Path("expenses.json")) -> None:
    new_list = [asdict(expense) for expense in expenses]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(new_list, f)


def save_budget(amount: float, path: Path = Path("budget.json")) -> None:
    budget = {"budget": amount}
    with open(path, "w") as f:
        json.dump(budget, f)


def load_budget(path: Path = Path("budget.json")) -> float | None:
    if not path.exists():
        return None
    try:
        with open(path) as f:
            data = json.load(f)
            if not isinstance(data, dict):
                raise TypeError("Not a dict")
            if not isinstance(data["budget"], (int, float)):
                raise TypeError("budget type is incorrect")
            if data["budget"] <= 0:
                raise ValueError("budget cannot be zero or negative")
            return data["budget"]
    except (json.JSONDecodeError, ValueError, TypeError, KeyError):
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = path.with_name(f"{path.stem}-{stamp}.json.bak")
        path.replace(backup)
        raise CorruptFileError(backup)


def make_app_dir() -> Path:
    app_dir = Path.home() / ".spendwise"
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir
