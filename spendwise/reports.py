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

def filter_expenses(expenses: list[Expense], category: str | None = None,
                 month: str | None = None) -> list[Expense]:
    result = []
    for expense in expenses:
        if category is not None and expense.category != category:
            continue
        if month is not None and not expense.date.startswith(month):
            continue
        result.append(expense)
    return result

def next_id(expenses: list[Expense]) -> int:
    highest = max((expense.id for expense in expenses), default=0) + 1
    return highest

def deletion(expense_id: int, expenses: list[Expense]) -> list[Expense]:
    if len(expenses) == 0:
        raise ValueError
    updated_expenses = [expense for expense in expenses if expense_id != expense.id]
    if len(updated_expenses) == len(expenses):
        raise ValueError
    return updated_expenses

def budget_used_percent(spent: float, budget: float) -> float:
    if budget <= 0:
        raise ValueError("Budget cannot be less than or equal to zero!")
    percentage = (spent/budget) * 100
    return percentage


    
        
