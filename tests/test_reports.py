import pytest

from spendwise.models import Expense
from spendwise.reports import (
    average_per_day,
    budget_used_percent,
    deletion,
    filter_expenses,
    next_id,
    total_by_category,
    total_for_month,
)


def make(amount, category="food", date="2026-10-08"):
    return Expense(1, date, amount, category, "")


def sample():
    return [
        make(10.0, "food", "2026-10-05"),
        make(20.0, "transport", "2026-10-12"),
        make(30.0, "food", "2026-11-02"),
    ]


def test_total_for_month_empty():
    assert total_for_month([], "2026-10") == 0.0


def test_total_for_month_single():
    assert total_for_month([make(15.0)], "2026-10") == 15.0


def test_total_for_month_double():
    assert total_for_month([make(15.0), make(20.0)], "2026-10") == 35.0


def test_total_for_month_diff_date():
    assert (
        total_for_month(
            [make(15.0, date="2025-10-23"), make(10.0, date="2026-10-22")], "2026-10"
        )
        == 10.0
    )


def test_total_for_month_diff_dates():
    assert (
        total_for_month(
            [make(15.0, date="2025-10-23"), make(10.0, date="2026-11-22")], "2026-10"
        )
        == 0.0
    )


def test_total_by_category_empty():
    assert total_by_category([]) == {}


def test_total_by_category_double():
    assert total_by_category([make(15.0), make(20.0)]) == {"food": 35.0}


def test_total_by_category_separate():
    assert total_by_category([make(15.0), make(20.0, "borrowed")]) == {
        "food": 15.0,
        "borrowed": 20.0,
    }


def test_average_per_day_empty():
    assert average_per_day([], "2026-10") == 0.0


def test_average_per_day_october():
    assert average_per_day(
        [make(15.0, date="2026-10-05"), make(20.0, date="2026-10-23")], "2026-10"
    ) == pytest.approx(35.0 / 31)


def test_average_per_day_ignores_other_months():
    assert average_per_day(
        [
            make(15.0, date="2026-10-05"),
            make(20.0, date="2026-10-23"),
            make(10.0, date="2026-11-05"),
        ],
        "2026-10",
    ) == pytest.approx(35.0 / 31)


def test_average_per_day_february():
    assert average_per_day([make(15.0, date="2026-02-03")], "2026-02") == pytest.approx(
        15.0 / 28
    )


def test_filter_by_category():
    result = filter_expenses(sample(), category="food")
    assert len(result) == 2
    assert result[0].amount == 10.0
    assert result[1].amount == 30.0


def test_filter_no_filters():
    result = filter_expenses(sample())
    assert len(result) == 3


def test_filter_by_month():
    result = filter_expenses(sample(), month="2026-10")
    assert len(result) == 2
    assert result[0].amount == 10.0
    assert result[1].amount == 20.0


def test_filter_by_category_and_month():
    result = filter_expenses(sample(), category="food", month="2026-10")
    assert len(result) == 1
    assert result[0].amount == 10.0


def test_filter_no_match():
    result = filter_expenses(sample(), category="rent")
    assert not result


def test_filter_empty_list():
    result = filter_expenses([], category="food")
    assert not result


def test_next_id_empty():
    assert next_id([]) == 1


def test_next_id_until_three():
    assert (
        next_id(
            [
                Expense(1, "2026-10-01", 5.0, "food", ""),
                Expense(2, "2026-10-02", 6.0, "food", ""),
                Expense(3, "2026-10-03", 7.0, "food", ""),
            ]
        )
        == 4
    )


def test_next_id_until_three_no_two():
    assert (
        next_id(
            [
                Expense(1, "2026-10-01", 5.0, "food", ""),
                Expense(3, "2026-10-03", 7.0, "food", ""),
            ]
        )
        == 4
    )


def test_delete_existing_id():
    assert deletion(
        2,
        [
            Expense(1, "2026-10-01", 5.0, "food", ""),
            Expense(2, "2026-10-02", 6.0, "food", ""),
            Expense(3, "2026-10-03", 7.0, "food", ""),
        ],
    ) == [
        Expense(1, "2026-10-01", 5.0, "food", ""),
        Expense(3, "2026-10-03", 7.0, "food", ""),
    ]


def test_delete_nonexisting_id():
    with pytest.raises(ValueError):
        deletion(
            2,
            [
                Expense(1, "2026-10-01", 5.0, "food", ""),
                Expense(3, "2026-10-03", 7.0, "food", ""),
            ],
        )


def test_delete_emptylist():
    with pytest.raises(ValueError):
        deletion(2, [])


def test_delete_single_id():
    assert deletion(1, [Expense(1, "2026-10-01", 5.0, "food", "")]) == []


def test_correct_budget_percent():
    spent = 74
    budget = 400
    assert budget_used_percent(spent, budget) == pytest.approx((74 / 400) * 100)


def test_no_budget_spent():
    spent = 0
    budget = 400
    assert budget_used_percent(spent, budget) == 0.0


def test_full_budget_spent():
    spent = 400
    budget = 400
    assert budget_used_percent(spent, budget) == 100.0


def test_overbudget():
    spent = 500
    budget = 400
    assert budget_used_percent(spent, budget) == pytest.approx((500 / 400) * 100)
