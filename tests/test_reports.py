from spendwise.reports import total_for_month, total_by_category, average_per_day
from spendwise.models import Expense
import pytest

def make(amount, category="food", date="2026-10-08"):
    return Expense(1, date, amount, category, "")

def test_total_for_month_empty():
    assert total_for_month([], "2026-10") == 0.0

def test_total_for_month_single():
    assert total_for_month([make(15.0)], "2026-10") == 15.0

def test_total_for_month_double():
    assert total_for_month([make(15.0), make(20.0)], "2026-10") == 35.0

def test_total_for_month_diff_date():
    assert total_for_month([make(15.0, date="2025-10-23"), make(10.0, date="2026-10-22")], "2026-10") == 10.0

def test_total_for_month_diff_dates():
    assert total_for_month([make(15.0, date="2025-10-23"), make(10.0, date="2026-11-22")], "2026-10") == 0.0

def test_total_by_category_empty():
    assert total_by_category([]) == {}

def test_total_by_category_double():
    assert total_by_category([make(15.0), make(20.0)]) == {'food': 35.0}

def test_total_by_category_separate():
    assert total_by_category([make(15.0), make(20.0, "borrowed")]) == {'food': 15.0, 'borrowed': 20.0}

def test_average_per_day_empty():
    assert average_per_day([], "2026-10") == 0.0

def test_average_per_day_october():
    assert average_per_day([make(15.0, date="2026-10-05"), make(20.0, date="2026-10-23")], "2026-10") == pytest.approx(35.0/31)

def test_average_per_day_ignores_other_months():
    assert average_per_day([make(15.0, date="2026-10-05"), make(20.0, date="2026-10-23"), make(10.0, date="2026-11-05")], "2026-10") == pytest.approx(35.0/31)

def test_average_per_day_february():
    assert average_per_day([make(15.0, date="2026-02-03")], "2026-02") == pytest.approx(15.0/28)