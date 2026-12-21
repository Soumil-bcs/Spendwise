import argparse
import csv
import datetime
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from spendwise.api import app
from spendwise.cli import amount_arg, category_arg, id_arg, main, month_arg
from spendwise.storage import add_expense, default_db_path, get_budget, get_expenses


def test_month_return():
    assert month_arg("2026-10") == "2026-10"


def test_invalid_month_return():
    with pytest.raises(argparse.ArgumentTypeError):
        month_arg("abc")


def test_nonexistent_month():
    with pytest.raises(argparse.ArgumentTypeError):
        month_arg("2026-13")


def test_amount_valid():
    assert amount_arg("12.5") == 12.5


@pytest.mark.parametrize("bad", ["abc", "0", "-5", "nan", "inf"])
def test_amount_rejects_bad_values(bad):
    with pytest.raises(argparse.ArgumentTypeError):
        amount_arg(bad)


def test_category_is_stripped():
    assert category_arg("  food ") == "food"


@pytest.mark.parametrize("bad", ["", "   "])
def test_category_rejects_blank(bad):
    with pytest.raises(argparse.ArgumentTypeError):
        category_arg(bad)


def test_id_valid():
    assert id_arg("3") == 3


@pytest.mark.parametrize("bad", ["abc", "0", "-2"])
def test_id_rejects_bad_values(bad):
    with pytest.raises(argparse.ArgumentTypeError):
        id_arg(bad)


@pytest.fixture
def fake_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    return tmp_path


def test_main_creates_app_dir_in_home(fake_home: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("sys.argv", ["spendwise", "--help"])
    try:
        main()
    except SystemExit:
        pass
    assert (fake_home / ".spendwise").is_dir()


def test_export_success(
    fake_home: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    monkeypatch.setattr(sys, "argv", ["prog", "add", "5", "food", "buy milk"])
    main()

    monkeypatch.setattr(
        sys, "argv", ["prog", "export", "--csv", str(tmp_path / "out.csv")]
    )

    main()

    p = tmp_path / "out.csv"
    assert (
        next(csv.DictReader(p.read_text(encoding="utf-8").splitlines()))["note"]
        == "buy milk"
    )


def test_export_os_error(fake_home: Path, monkeypatch: pytest.MonkeyPatch, capsys):
    def raise_os_error(*args, **kwargs):
        raise OSError("disk error")

    monkeypatch.setattr(sys, "argv", ["prog", "export", "--csv", "out.csv"])
    monkeypatch.setattr("spendwise.cli.export_csv", raise_os_error)

    with pytest.raises(SystemExit) as exc:
        main()

    assert exc.value.code == 1
    assert "disk error" in capsys.readouterr().out


def test_export_filters_by_category(fake_home, monkeypatch, tmp_path):
    p = tmp_path / "out.csv"

    monkeypatch.setattr(sys, "argv", ["prog", "add", "5", "food", "lunch"])
    main()
    monkeypatch.setattr(sys, "argv", ["prog", "add", "3", "travel", "bus"])
    main()

    monkeypatch.setattr(
        sys, "argv", ["prog", "export", "--csv", str(p), "--category", "food"]
    )
    main()

    rows = list(csv.DictReader(p.read_text(encoding="utf-8").splitlines()))
    assert len(rows) == 1
    assert rows[0]["category"] == "food"


def run(monkeypatch, *args):
    """Run the CLI as if typed in a terminal: spendwise <args>."""
    monkeypatch.setattr(sys, "argv", ["spendwise", *args])
    main()


def test_budget_command_saves_in_the_database(fake_home, monkeypatch):
    run(monkeypatch, "budget", "100")

    assert get_budget(default_db_path()) == 100.0


def test_budget_command_does_not_overwrite_expenses(fake_home, monkeypatch):
    run(monkeypatch, "add", "5", "food", "lunch")
    run(monkeypatch, "budget", "100")

    saved = get_expenses(default_db_path())
    assert len(saved) == 1
    assert saved[0].category == "food"


def test_commands_do_not_write_to_the_current_folder(fake_home, monkeypatch, tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)

    run(monkeypatch, "budget", "100")
    run(monkeypatch, "add", "5", "food", "lunch")

    assert list(work.iterdir()) == []


@pytest.mark.parametrize(
    "budget, expected",
    [
        ("100", "20% used"),
        ("25", "Warning! Your budget has exceeded 80%!"),
        ("20", "Alert! You have reached your budget limit!"),
    ],
)
def test_summary_uses_budget_set_by_budget_command(
    fake_home, monkeypatch, capsys, budget, expected
):
    month = datetime.date.today().strftime("%Y-%m")

    monkeypatch.setattr(sys, "argv", ["prog", "add", "20", "food", "lunch"])
    main()
    monkeypatch.setattr(sys, "argv", ["prog", "budget", budget])
    main()
    capsys.readouterr()

    monkeypatch.setattr(sys, "argv", ["prog", "summary", "--month", month])
    main()

    assert expected in capsys.readouterr().out


# ---------------------------------------------------------------------------
# Commands use the SQLite database
# ---------------------------------------------------------------------------


def test_add_writes_to_the_database(fake_home, monkeypatch):
    run(monkeypatch, "add", "5", "food", "lunch")

    stored = get_expenses(default_db_path())

    assert len(stored) == 1
    assert (stored[0].amount, stored[0].category, stored[0].note) == (
        5.0,
        "food",
        "lunch",
    )


def test_add_no_longer_creates_json_files(fake_home, monkeypatch):
    run(monkeypatch, "add", "5", "food", "lunch")

    app_dir = fake_home / ".spendwise"
    assert not (app_dir / "expenses.json").exists()
    assert not (app_dir / "budget.json").exists()


def test_add_prints_the_id_chosen_by_the_database(fake_home, monkeypatch, capsys):
    run(monkeypatch, "add", "5", "food", "lunch")
    run(monkeypatch, "add", "7.5", "travel", "bus")

    assert "Added expense #2: $7.50 (travel)" in capsys.readouterr().out


def test_list_shows_expenses_stored_in_the_database(fake_home, monkeypatch, capsys):
    add_expense(default_db_path(), "2026-12-01", 12.5, "food", "from storage")

    run(monkeypatch, "list")

    assert "from storage" in capsys.readouterr().out


def test_list_filters_by_category(fake_home, monkeypatch, capsys):
    add_expense(default_db_path(), "2026-12-01", 5.0, "food", "lunch")
    add_expense(default_db_path(), "2026-12-01", 9.0, "travel", "bus")

    run(monkeypatch, "list", "--category", "food")

    out = capsys.readouterr().out
    assert "lunch" in out
    assert "bus" not in out


def test_delete_removes_the_expense_from_the_database(fake_home, monkeypatch):
    run(monkeypatch, "add", "5", "food", "lunch")

    run(monkeypatch, "delete", "1")

    assert get_expenses(default_db_path()) == []


def test_delete_unknown_id_exits_with_1(fake_home, monkeypatch, capsys):
    with pytest.raises(SystemExit) as exc:
        run(monkeypatch, "delete", "99")

    assert exc.value.code == 1
    assert capsys.readouterr().err != ""


def test_corrupt_database_is_reported_and_replaced(fake_home, monkeypatch, capsys):
    db = default_db_path()
    db.write_bytes(b"this is definitely not a sqlite database " * 10)

    run(monkeypatch, "list")

    captured = capsys.readouterr()
    assert "corrupt" in captured.err.lower()
    assert "empty" in captured.out
    assert len(list(db.parent.glob("*.bak"))) == 1


def test_cli_works_again_after_a_corrupt_database(fake_home, monkeypatch):
    default_db_path().write_bytes(b"this is definitely not a sqlite database " * 10)
    run(monkeypatch, "list")

    run(monkeypatch, "add", "5", "food", "lunch")

    assert len(get_expenses(default_db_path())) == 1


# ---------------------------------------------------------------------------
# The CLI and the API share one database
# ---------------------------------------------------------------------------


def test_expense_added_by_the_cli_is_visible_to_the_api(fake_home, monkeypatch):
    run(monkeypatch, "add", "5", "food", "lunch")

    rows = TestClient(app).get("/expenses").json()

    assert len(rows) == 1
    assert rows[0]["note"] == "lunch"


def test_expense_added_by_the_api_is_visible_to_the_cli(fake_home, monkeypatch, capsys):
    TestClient(app).post(
        "/expenses", json={"amount": 8, "category": "travel", "note": "from api"}
    )

    run(monkeypatch, "list")

    assert "from api" in capsys.readouterr().out


def test_budget_set_by_the_cli_is_visible_to_the_api(fake_home, monkeypatch):
    run(monkeypatch, "budget", "100")

    response = TestClient(app).get("/budget")

    assert response.json() == {"amount": 100.0}


def test_expense_deleted_by_the_api_disappears_from_the_cli(
    fake_home, monkeypatch, capsys
):
    run(monkeypatch, "add", "5", "food", "lunch")
    TestClient(app).delete("/expenses/1")
    capsys.readouterr()

    run(monkeypatch, "list")

    assert "currently empty" in capsys.readouterr().out


def test_add_warns_at_80_percent_of_the_budget(fake_home, monkeypatch, capsys):
    run(monkeypatch, "budget", "25")
    capsys.readouterr()

    run(monkeypatch, "add", "20", "food", "lunch")

    assert "Warning! Your budget has exceeded 80%!" in capsys.readouterr().out


def test_add_alerts_when_the_budget_is_reached(fake_home, monkeypatch, capsys):
    run(monkeypatch, "budget", "20")
    capsys.readouterr()

    run(monkeypatch, "add", "20", "food", "lunch")

    assert "Alert! You have reached your budget limit!" in capsys.readouterr().out


def test_add_is_quiet_below_80_percent(fake_home, monkeypatch, capsys):
    run(monkeypatch, "budget", "100")
    capsys.readouterr()

    run(monkeypatch, "add", "20", "food", "lunch")

    out = capsys.readouterr().out
    assert "Warning" not in out
    assert "Alert" not in out
