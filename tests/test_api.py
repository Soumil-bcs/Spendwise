"""API tests (Milestone 7, Step 2). No server is started: TestClient calls the
app in-process, like a fast fake browser.

How to read this file
---------------------
Most tests are complete: read them to learn the pattern.
The important ones have ONE line left blank, written like this:

    assert response.status_code == ...  # TODO: which HTTP status code?

`...` makes the test fail until you type the real value.

Run:   python -m pytest tests/test_api.py -q
One:   python -m pytest tests/test_api.py -k budget -q
Common status codes: 200 OK, 201 Created, 204 No Content, 404 Not Found,
422 Unprocessable (the request body or query failed validation).
"""

import datetime

import pytest
from fastapi.testclient import TestClient

from spendwise.api import app, get_db_path
from spendwise.storage import get_expenses


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test.db"


@pytest.fixture
def client(db_path):
    """A test client whose database is a temporary file.

    dependency_overrides swaps get_db_path for a function returning db_path,
    so every endpoint (they all take DbPath) uses the temporary file.
    """
    app.dependency_overrides[get_db_path] = lambda: db_path
    yield TestClient(app)
    app.dependency_overrides.clear()


def add(client, **overrides):
    """POST one expense and return the response. Override any field."""
    body = {"amount": 10.0, "category": "food", "note": "", "date": "2026-12-01"}
    body.update(overrides)
    return client.post("/expenses", json=body)


# ---------------------------------------------------------------------------
# Creating and listing expenses
# ---------------------------------------------------------------------------


def test_list_is_empty_at_first(client):
    response = client.get("/expenses")

    assert response.status_code == 200
    assert response.json() == []


def test_create_expense_returns_201(client):
    response = add(client, amount=12.5, note="lunch")

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert (body["date"], body["amount"], body["category"], body["note"]) == (
        "2026-12-01",
        12.5,
        "food",
        "lunch",
    )


def test_date_defaults_to_today(client):
    response = client.post("/expenses", json={"amount": 5, "category": "food"})

    assert response.json()["date"] == datetime.date.today().isoformat()


def test_created_expense_appears_in_the_list(client):
    created = add(client).json()

    assert client.get("/expenses").json() == [created]


def test_category_is_trimmed(client):
    response = add(client, category="  food  ")

    assert response.json()["category"] == "food"


@pytest.mark.parametrize("bad", [0, -5, "abc"])
def test_bad_amount_is_rejected(client, bad):
    response = add(client, amount=bad)

    assert response.status_code == 422
    assert client.get("/expenses").json() == []


@pytest.mark.parametrize("bad", ["", "   "])
def test_blank_category_is_rejected(client, bad):
    response = add(client, category=bad)

    assert response.status_code == 422


def test_missing_amount_is_rejected(client):
    response = client.post("/expenses", json={"category": "food"})

    assert response.status_code == 422


def test_bad_date_format_is_rejected(client):
    response = add(client, date="12/01/2026")

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------


def test_filter_by_category(client):
    add(client, category="food")
    add(client, category="travel")

    rows = client.get("/expenses", params={"category": "food"}).json()

    assert len(rows) == 1
    assert rows[0]["category"] == "food"


def test_filter_by_month(client):
    add(client, date="2026-11-30")
    december = add(client, date="2026-12-01").json()

    rows = client.get("/expenses", params={"month": "2026-12"}).json()

    assert rows == [december]


@pytest.mark.parametrize("bad", ["2026-13", "12-2026", "december"])
def test_bad_month_filter_is_rejected(client, bad):
    response = client.get("/expenses", params={"month": bad})

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Deleting
# ---------------------------------------------------------------------------


def test_delete_expense(client):
    created = add(client).json()

    response = client.delete(f"/expenses/{created['id']}")

    assert response.status_code == 204
    assert client.get("/expenses").json() == []


def test_delete_unknown_id_returns_404(client):
    response = client.delete("/expenses/999")

    assert response.status_code == 404


def test_delete_leaves_other_expenses_alone(client):
    first = add(client).json()
    second = add(client).json()

    client.delete(f"/expenses/{first['id']}")

    assert client.get("/expenses").json() == [second]


# ---------------------------------------------------------------------------
# Budget
# ---------------------------------------------------------------------------


def test_budget_is_404_before_it_is_set(client):
    assert client.get("/budget").status_code == 404


def test_set_then_get_budget(client):
    put = client.put("/budget", json={"amount": 250.5})

    assert put.status_code == 200
    assert put.json() == {"amount": 250.5}
    assert client.get("/budget").json() == {"amount": 250.5}


@pytest.mark.parametrize("bad", [0, -50, "abc"])
def test_bad_budget_is_rejected(client, bad):
    response = client.put("/budget", json={"amount": bad})

    assert response.status_code == 422
    assert client.get("/budget").status_code == 404


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------


def test_summary_requires_a_month(client):
    assert client.get("/summary").status_code == 422


def test_summary_of_an_empty_month(client):
    body = client.get("/summary", params={"month": "2026-12"}).json()

    assert body["total"] == 0.0
    assert body["level"] == "no_budget"


def test_summary_without_a_budget(client):
    add(client, amount=20.0)

    body = client.get("/summary", params={"month": "2026-12"}).json()

    assert body == {
        "month": "2026-12",
        "total": 20.0,
        "budget": None,
        "percent_used": None,
        "level": "no_budget",
    }


def test_summary_percent_used(client):
    add(client, amount=20.0)
    client.put("/budget", json={"amount": 24.0})

    body = client.get("/summary", params={"month": "2026-12"}).json()

    expected = round(20 / 24 * 100, 2)  # 83.33
    assert body["percent_used"] == pytest.approx(expected, abs=0.01)


@pytest.mark.parametrize(
    "budget, level",
    [(100.0, "ok"), (24.0, "warning"), (20.0, "exceeded")],
)
def test_summary_level(client, budget, level):
    add(client, amount=20.0)
    client.put("/budget", json={"amount": budget})

    body = client.get("/summary", params={"month": "2026-12"}).json()

    assert body["level"] == level


def test_summary_level_uses_the_unrounded_percent(client):
    """799.96 of 1000.00 is 79.996%: shown as 80.0, but still under 80%."""
    add(client, amount=799.96)
    client.put("/budget", json={"amount": 1000.0})

    body = client.get("/summary", params={"month": "2026-12"}).json()

    assert body["percent_used"] == 80.0
    assert body["level"] == "ok"


def test_summary_ignores_other_months(client):
    add(client, amount=20.0, date="2026-11-15")

    body = client.get("/summary", params={"month": "2026-12"}).json()

    assert body["total"] == 0.0


# ---------------------------------------------------------------------------
# The API and storage share one database file
# ---------------------------------------------------------------------------


def test_api_writes_to_the_database_file(client, db_path):
    created = add(client).json()

    stored = get_expenses(db_path)

    assert [e.id for e in stored] == [created["id"]]


def test_openapi_describes_the_expenses_endpoint(client):
    schema = client.get("/openapi.json").json()

    assert "/expenses" in schema["paths"]
