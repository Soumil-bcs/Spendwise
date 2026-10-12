from spendwise.models import Expense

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