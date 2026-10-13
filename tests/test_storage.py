from spendwise.storage import save_expenses, load_expenses
from spendwise.models import Expense


def test_save_then_load_round_trip(tmp_path):
    p = tmp_path / "expenses.json"
    original = [Expense(1, "2026-10-08", 15.0, "food", ""), Expense(2, "2026-10-09", 20.0, "food", "")]
    save_expenses(original, p)
    loaded = load_expenses(p)
    assert loaded == original