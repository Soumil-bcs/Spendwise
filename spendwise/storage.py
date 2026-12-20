import csv
import datetime
import json
import sqlite3
from contextlib import closing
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


def save_expenses(expenses: list[Expense], path: Path) -> None:
    new_list = [asdict(expense) for expense in expenses]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(new_list, f)


def save_budget(amount: float, path: Path) -> None:
    budget = {"budget": amount}
    with open(path, "w") as f:
        json.dump(budget, f)


def load_budget(path: Path) -> float | None:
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


# ---------------------------------------------------------------------------
# SQLite storage (Milestone 7)
# The old JSON functions above stay until the CLI switches over (Step 4).
# ---------------------------------------------------------------------------

_SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    date         TEXT    NOT NULL,
    amount_cents INTEGER NOT NULL,
    category     TEXT    NOT NULL,
    note         TEXT    NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS budget (
    id           INTEGER PRIMARY KEY CHECK (id = 1),
    amount_cents INTEGER NOT NULL
);
"""

_EXPENSE_COLUMNS = "id, date, amount_cents, category, note"


def _connect(path: Path) -> sqlite3.Connection:
    """Open the database and create the tables on first use.

    A damaged file is renamed to a timestamped .bak and CorruptFileError is
    raised, like load_expenses does for JSON. The next call starts fresh.
    """
    conn = sqlite3.connect(path)
    try:
        conn.executescript(_SCHEMA)
    except sqlite3.OperationalError:
        # A subclass of DatabaseError, so it must come first. Things like
        # "database is locked" are NOT corruption: never rename the file.
        conn.close()
        raise
    except sqlite3.DatabaseError:
        conn.close()  # Windows cannot rename a file that is still open.
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = path.with_name(f"{path.stem}-{stamp}.db.bak")
        path.replace(backup)
        raise CorruptFileError(backup)
    return conn


def _from_cents(cents: int) -> float:
    return cents / 100


def _to_cents(amount: float) -> int:
    return round(amount * 100)


def _row_to_expense(row: tuple) -> Expense:
    """Turn a row from _EXPENSE_COLUMNS into an Expense."""
    id_, date, cents, category, note = row
    return Expense(
        id=id_, date=date, amount=_from_cents(cents), category=category, note=note
    )


def add_expense(
    path: Path, date: str, amount: float, category: str, note: str
) -> Expense:
    """Insert one expense and return it with the id the database gave it."""
    with closing(_connect(path)) as conn, conn:
        cursor = conn.execute(
            "INSERT INTO expenses (date, amount_cents, category, note) VALUES (?, ?, ?, ?)",
            (date, _to_cents(amount), category, note),
        )
        last_id = cursor.lastrowid
        row = conn.execute(
            f"SELECT {_EXPENSE_COLUMNS} FROM expenses WHERE id = ?",
            (last_id,),
        ).fetchone()
        return _row_to_expense(row)


def get_expenses(path: Path) -> list[Expense]:
    """Return every expense, oldest id first. A new database returns []."""
    with closing(_connect(path)) as conn:
        sql = f"SELECT {_EXPENSE_COLUMNS} FROM expenses ORDER BY id"
        rows = conn.execute(sql).fetchall()
        return [_row_to_expense(row) for row in rows]


def delete_expense(path: Path, expense_id: int) -> None:
    """Delete one expense by id. Raise ValueError if the id doesn't exist."""
    with closing(_connect(path)) as conn, conn:
        cursor = conn.execute(
            "DELETE FROM expenses WHERE id = ?",
            (expense_id,),
        )
        if cursor.rowcount == 0:
            raise ValueError("No such id exists")


def set_budget(path: Path, amount: float) -> None:
    """Save the monthly budget (integer cents), replacing any earlier one."""
    if amount <= 0:
        raise ValueError("Amount cannot be zero or less")
    cents = _to_cents(amount)
    with closing(_connect(path)) as conn, conn:
        conn.execute(
            "INSERT OR REPLACE INTO budget (id, amount_cents) VALUES (1, ?)",
            (cents,),
        )


def get_budget(path: Path) -> float | None:
    """Return the budget as a float, or None if it was never set."""
    with closing(_connect(path)) as conn:
        row = conn.execute("SELECT amount_cents FROM budget WHERE id=1").fetchone()
        if row is None:
            return None
        return _from_cents(row[0])
