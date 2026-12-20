"""Tests for the SQLite storage functions (Milestone 7, Step 1).

How to read this file
---------------------
Most tests are complete: read them to learn the pattern.
The important ones have ONE line left blank, written like this:

    assert something == ...  # TODO: what should it be?

`...` is Python's Ellipsis. It makes the test fail loudly until you replace it
with the real expected value. Work out what the value should be, type it in,
and run the test.

Run only this file:   python -m pytest tests/test_sqlite_storage.py -q
Run one test:         python -m pytest tests/test_sqlite_storage.py -k cents -q

Pattern for every test: Arrange (set up), Act (call the function), Assert.
"""

import sqlite3
from contextlib import closing

import pytest

from spendwise.models import Expense
from spendwise.storage import (
    CorruptFileError,
    add_expense,
    delete_expense,
    get_budget,
    get_expenses,
    set_budget,
)


@pytest.fixture
def db(tmp_path):
    """A path to a database file that does not exist yet.

    tmp_path is a fresh folder for each test, so tests never share data and
    never touch your real ~/.spendwise folder.
    """
    return tmp_path / "test.db"


def read_raw(db, sql, params=()):
    """Run a query against the file directly, bypassing storage.py.

    Tests use this to check what is REALLY stored, such as integer cents.
    closing() makes sure the connection is closed even if the query fails.
    """
    with closing(sqlite3.connect(db)) as raw:
        return raw.execute(sql, params).fetchall()


# ---------------------------------------------------------------------------
# Expenses: adding and reading
# ---------------------------------------------------------------------------


def test_fresh_database_has_no_expenses(db):
    assert get_expenses(db) == []


def test_add_returns_expense_with_database_id(db):
    created = add_expense(db, "2026-12-01", 12.5, "food", "lunch")

    assert isinstance(created, Expense)
    assert isinstance(created.id, int)
    assert (created.date, created.amount, created.category, created.note) == (
        "2026-12-01",
        12.5,
        "food",
        "lunch",
    )


def test_add_then_get_round_trips(db):
    created = add_expense(db, "2026-12-01", 12.5, "food", "lunch")

    assert get_expenses(db) == [created]


def test_get_expenses_returns_oldest_first(db):
    first = add_expense(db, "2026-12-01", 5.0, "food", "a")
    second = add_expense(db, "2026-12-02", 6.0, "food", "b")

    assert get_expenses(db) == [first, second]


def test_ids_are_unique_and_increasing(db):
    first = add_expense(db, "2026-12-01", 5.0, "food", "")
    second = add_expense(db, "2026-12-01", 5.0, "food", "")

    assert second.id > first.id


def test_add_is_committed_to_the_file(db):
    """A different connection must see the row, proving it was committed."""
    add_expense(db, "2026-12-01", 5.0, "food", "")

    rows = read_raw(db, "SELECT COUNT(*) FROM expenses")

    assert rows[0][0] == 1


def test_sql_in_a_note_is_stored_as_text_not_run(db):
    """Placeholders (?) keep user text from being treated as SQL."""
    nasty = "x'); DROP TABLE expenses; --"
    created = add_expense(db, "2026-12-01", 5.0, "food", nasty)

    assert get_expenses(db) == [created]
    assert created.note == nasty


# ---------------------------------------------------------------------------
# Money is stored as integer cents
# ---------------------------------------------------------------------------


def test_amount_survives_the_cents_conversion(db):
    """19.99 is the classic trap: int(19.99 * 100) is 1998, not 1999."""
    add_expense(db, "2026-12-01", 19.99, "food", "")

    loaded = get_expenses(db)[0]

    assert loaded.amount == 19.99


def test_amount_is_stored_as_integer_cents(db):
    add_expense(db, "2026-12-01", 19.99, "food", "")

    stored = read_raw(db, "SELECT amount_cents FROM expenses")[0][0]

    assert stored == 1999


# ---------------------------------------------------------------------------
# Deleting
# ---------------------------------------------------------------------------


def test_delete_removes_only_that_expense(db):
    first = add_expense(db, "2026-12-01", 5.0, "food", "a")
    second = add_expense(db, "2026-12-02", 6.0, "food", "b")

    delete_expense(db, first.id)

    assert get_expenses(db) == [second]


def test_delete_missing_id_raises(db):
    add_expense(db, "2026-12-01", 5.0, "food", "")

    with pytest.raises(ValueError):
        delete_expense(db, 999)


def test_delete_missing_id_deletes_nothing(db):
    kept = add_expense(db, "2026-12-01", 5.0, "food", "")

    with pytest.raises(ValueError):
        delete_expense(db, 999)

    assert get_expenses(db) == [kept]


def test_deleted_ids_are_not_reused(db):
    """AUTOINCREMENT promises an id is never handed out twice."""
    add_expense(db, "2026-12-01", 5.0, "food", "")
    second = add_expense(db, "2026-12-02", 6.0, "food", "")
    delete_expense(db, second.id)

    third = add_expense(db, "2026-12-03", 7.0, "food", "")

    assert third.id > second.id


# ---------------------------------------------------------------------------
# Budget
# ---------------------------------------------------------------------------


def test_budget_is_none_before_it_is_set(db):
    assert get_budget(db) is None


def test_set_budget_then_get_budget(db):
    set_budget(db, 250.5)

    assert get_budget(db) == 250.5


def test_set_budget_twice_keeps_the_latest(db):
    set_budget(db, 100.0)
    set_budget(db, 200.0)

    assert get_budget(db) == 200.0


def test_budget_is_stored_as_integer_cents(db):
    set_budget(db, 250.5)

    stored_budget = read_raw(db, "SELECT amount_cents FROM budget")[0][0]

    assert stored_budget == 25050


def test_set_budget_twice_leaves_a_single_row(db):
    set_budget(db, 100.0)
    set_budget(db, 200.0)

    rows = read_raw(db, "SELECT COUNT(*) FROM budget")

    assert rows[0][0] == 1


@pytest.mark.parametrize("bad", [0, -50])
def test_set_budget_rejects_zero_and_negative(db, bad):
    with pytest.raises(ValueError):
        set_budget(db, bad)

    assert get_budget(db) is None


# ---------------------------------------------------------------------------
# Corruption: same idea as the JSON version
# ---------------------------------------------------------------------------


def test_corrupt_database_is_backed_up(db):
    db.write_bytes(b"this is definitely not a sqlite database " * 10)

    with pytest.raises(CorruptFileError):
        get_expenses(db)

    backups = list(db.parent.glob("*.bak"))
    assert len(backups) == 1
    assert not db.exists()


@pytest.mark.parametrize("reader", [get_expenses, get_budget])
def test_every_function_reports_a_corrupt_database(db, reader):
    db.write_bytes(b"this is definitely not a sqlite database " * 10)

    with pytest.raises(CorruptFileError):
        reader(db)


def test_a_new_database_is_created_after_corruption(db):
    db.write_bytes(b"this is definitely not a sqlite database " * 10)
    with pytest.raises(CorruptFileError):
        get_expenses(db)

    created = add_expense(db, "2026-12-01", 5.0, "food", "")

    assert get_expenses(db) == [created]
