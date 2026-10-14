from spendwise.models import Expense
import calendar

def total_by_category(expenses: list[Expense]) -> dict[str, float]:
    totals = {}
    for expense in expenses:
        totals[expense.category] = totals.get(expense.category, 0) + expense.amount
    return totals

def total_for_month(expenses: list[Expense], month: str) -> float:
    total = 0.0
    for expense in expenses:
        if expense.date.startswith(month):
            total += expense.amount
    return total

def average_per_day(expenses: list[Expense], month: str) -> float:
    month_total = total_for_month(expenses, month)
    y, m = month.split("-")
    year, mon = int(y), int(m)
    _, days = calendar.monthrange(year, mon)
    return month_total/days