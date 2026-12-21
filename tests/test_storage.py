import csv
from pathlib import Path

import pytest

from spendwise.models import Expense
from spendwise.storage import (
    export_csv,
    make_app_dir,
)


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
