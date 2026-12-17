import csv
import json
from pathlib import Path
import os
import pytest

from spendwise.models import Expense
from spendwise.storage import (
    CorruptFileError,
    export_csv,
    load_budget,
    load_expenses,
    make_app_dir,
    save_budget,
    save_expenses,
)


def test_save_then_load_round_trip(tmp_path):
    p = tmp_path / "expenses.json"
    original = [
        Expense(1, "2026-10-08", 15.0, "food", ""),
        Expense(2, "2026-10-09", 20.0, "food", ""),
    ]
    save_expenses(original, p)
    loaded = load_expenses(p)
    assert loaded == original


def test_load_missing_file_returns_empty(tmp_path):
    p = tmp_path / "expenses.json"
    assert load_expenses(p) == []


def test_load_corrupt_json_raises(tmp_path):
    p = tmp_path / "expenses.json"
    p.write_text("[1,2")
    with pytest.raises(CorruptFileError):
        load_expenses(p)


def test_load_wrong_shape_raises(tmp_path):
    p = tmp_path / "expenses.json"
    p.write_text("{}")
    with pytest.raises(CorruptFileError):
        load_expenses(p)


def test_corrupt_file_is_backed_up(tmp_path):
    p = tmp_path / "expenses.json"
    p.write_text("[1,3")
    with pytest.raises(CorruptFileError):
        load_expenses(p)
    bak_files = list(tmp_path.glob("*.bak"))
    assert len(bak_files) == 1
    assert not p.exists()
    assert bak_files[0].read_text() == "[1,3"


def test_save_and_load_budget(tmp_path):
    p = tmp_path / "budget.json"
    save_budget(200.0, p)
    loaded = load_budget(p)
    assert loaded == 200.0


def test_load_nonexisting_budget_file(tmp_path):
    p = tmp_path / "budget.json"
    assert load_budget(p) is None


def test_save_budget_twice(tmp_path):
    p = tmp_path / "budget.json"
    save_budget(100.0, p)
    save_budget(200.0, p)
    assert load_budget(p) == 200.0


def test_load_corrupted_budgetjson(tmp_path):
    p = tmp_path / "budget.json"
    p.write_text("{abc")
    with pytest.raises(CorruptFileError):
        load_budget(p)


def test_empty_dict(tmp_path):
    p = tmp_path / "budget.json"
    p.write_text("{}")
    with pytest.raises(CorruptFileError):
        load_budget(p)


def test_wrong_key(tmp_path):
    p = tmp_path / "budget.json"
    budget = {"expenses": 200.0}
    p.write_text(json.dumps(budget))
    with pytest.raises(CorruptFileError):
        load_budget(p)


def test_wrong_value_type(tmp_path):
    p = tmp_path / "budget.json"
    budget = {"budget": "abc"}
    p.write_text(json.dumps(budget))
    with pytest.raises(CorruptFileError):
        load_budget(p)


def test_budget_is_zero(tmp_path):
    p = tmp_path / "budget.json"
    budget = {"budget": 0}
    p.write_text(json.dumps(budget))
    with pytest.raises(CorruptFileError):
        load_budget(p)


def test_budget_is_negative(tmp_path):
    p = tmp_path / "budget.json"
    budget = {"budget": -50}
    p.write_text(json.dumps(budget))
    with pytest.raises(CorruptFileError):
        load_budget(p)


@pytest.fixture
def fake_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    return tmp_path


def test_creates_spendwise_directory_when_missing(fake_home: Path):
    result = make_app_dir()

    expected = fake_home / ".spendwise"
    assert isinstance(result, Path)
    assert result == expected
    assert result.is_dir()


def test_succeeds_when_directory_already_exists(fake_home: Path):
    existing_dir = fake_home / ".spendwise"
    existing_dir.mkdir()
    db_file = existing_dir / "expenses.db"
    db_file.write_text("existing data")

    result = make_app_dir()

    assert result == existing_dir
    assert db_file.read_text() == "existing data"


def test_raises_if_spendwise_path_is_a_file(fake_home: Path):
    blocking_file = fake_home / ".spendwise"
    blocking_file.write_text("not a folder")

    with pytest.raises(FileExistsError):
        make_app_dir()


def test_raises_on_permission_error(fake_home: Path, monkeypatch: pytest.MonkeyPatch):
    def fail_mkdir(self, *args, **kwargs):
        raise PermissionError("Permission denied")

    monkeypatch.setattr(Path, "mkdir", fail_mkdir)

    with pytest.raises(PermissionError):
        make_app_dir()


def test_export_csv_writes_header_and_rows(tmp_path):
    p = tmp_path / "out.csv"
    expenses = [Expense(1, "2026-10-08", 15.0, "food", "lunch")]

    export_csv(expenses, p)

    lines = p.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "id,date,amount,category,note"
    assert lines[1] == "1,2026-10-08,15.0,food,lunch"


def test_multiple_variable_notes(tmp_path):
    p = tmp_path / "out.csv"
    expenses = [Expense(1, "2026-10-08", 15.0, "food", 'bought "milk", eggs')]

    export_csv(expenses, p)

    assert (
        next(csv.DictReader(p.read_text(encoding="utf-8").splitlines()))["note"]
        == 'bought "milk", eggs'
    )


def test_export_empty_list(tmp_path):
    p = tmp_path / "out.csv"
    expenses = []

    export_csv(expenses, p)

    lines = p.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "id,date,amount,category,note"
    assert len(lines) == 1
