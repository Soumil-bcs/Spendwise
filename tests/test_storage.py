from spendwise.storage import save_expenses, load_expenses, CorruptFileError
from spendwise.models import Expense
import pytest

def test_save_then_load_round_trip(tmp_path):
    p = tmp_path / "expenses.json"
    original = [Expense(1, "2026-10-08", 15.0, "food", ""), Expense(2, "2026-10-09", 20.0, "food", "")]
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