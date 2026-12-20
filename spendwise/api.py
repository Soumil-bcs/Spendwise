"""Spendwise web API.

Run it:      uvicorn spendwise.api:app --reload
Then open:   http://127.0.0.1:8000/docs

Endpoints:

  GET    /expenses?category=&month=   200  list of expenses (filters optional)
  POST   /expenses                    201  create one, returns it with its id
  DELETE /expenses/{expense_id}       204  no body; 404 if the id is unknown
  GET    /budget                      200  {"amount": ...}; 404 if never set
  PUT    /budget                      200  set the budget, returns it
  GET    /summary?month=YYYY-MM       200  totals and budget status

Invalid input (wrong type, amount <= 0, empty category, bad month or date)
is rejected with 422 by the Pydantic models and Query patterns below.
"""

from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field, StringConstraints

from spendwise.reports import budget_used_percent, filter_expenses, total_for_month
from spendwise.storage import (
    add_expense,
    delete_expense,
    get_budget,
    get_expenses,
    make_app_dir,
    set_budget,
)

app = FastAPI(title="Spendwise")

MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"
DATE_PATTERN = r"^\d{4}-\d{2}-\d{2}$"


# The database path is a dependency so tests can swap in a temporary file with
# app.dependency_overrides and never touch the real ~/.spendwise folder.
def get_db_path() -> Path:
    return make_app_dir() / "spendwise.db"


DbPath = Annotated[Path, Depends(get_db_path)]


class ExpenseIn(BaseModel):
    amount: float = Field(gt=0)
    category: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1),
    ]
    note: str = ""
    # When omitted, create_expense uses today's date.
    date: str | None = Field(default=None, pattern=DATE_PATTERN)


class ExpenseOut(BaseModel):
    id: int
    date: str
    amount: float
    category: str
    note: str


class BudgetIn(BaseModel):
    amount: float = Field(gt=0)


class BudgetOut(BaseModel):
    amount: float


class SummaryOut(BaseModel):
    month: str
    total: float
    budget: float | None
    percent_used: float | None
    level: Literal["no_budget", "ok", "warning", "exceeded"]


@app.get("/expenses", response_model=list[ExpenseOut])
def list_expenses(
    db: DbPath,
    category: str | None = None,
    month: str | None = Query(default=None, pattern=MONTH_PATTERN),
):
    expenses = get_expenses(db)
    return filter_expenses(expenses, category=category, month=month)


@app.post(
    "/expenses",
    response_model=ExpenseOut,
    status_code=status.HTTP_201_CREATED,
)
def create_expense(body: ExpenseIn, db: DbPath):
    expense_date = body.date if body.date is not None else date.today().isoformat()
    return add_expense(
        db,
        amount=body.amount,
        category=body.category,
        note=body.note,
        date=expense_date,
    )


@app.delete(
    "/expenses/{expense_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_expense(expense_id: int, db: DbPath):
    try:
        delete_expense(db, expense_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@app.get("/budget", response_model=BudgetOut)
def read_budget(db: DbPath):
    amount = get_budget(db)
    if amount is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget has not been set.",
        )
    return BudgetOut(amount=amount)


@app.put("/budget", response_model=BudgetOut)
def write_budget(body: BudgetIn, db: DbPath):
    set_budget(db, body.amount)
    return BudgetOut(amount=body.amount)


@app.get("/summary", response_model=SummaryOut)
def read_summary(
    db: DbPath,
    month: Annotated[str, Query(pattern=MONTH_PATTERN)],
):
    expenses = filter_expenses(get_expenses(db), month=month)
    total = total_for_month(expenses, month)
    budget = get_budget(db)

    if budget is None:
        return SummaryOut(
            month=month,
            total=total,
            budget=None,
            percent_used=None,
            level="no_budget",
        )

    raw_percent = budget_used_percent(total, budget)
    if raw_percent >= 100:
        level = "exceeded"
    elif raw_percent >= 80:
        level = "warning"
    else:
        level = "ok"

    return SummaryOut(
        month=month,
        total=total,
        budget=budget,
        percent_used=round(raw_percent, 2),
        level=level,
    )
