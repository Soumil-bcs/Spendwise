import argparse
import csv
import datetime
import json
import sys
from pathlib import Path

import pytest

from spendwise.cli import amount_arg, category_arg, id_arg, main, month_arg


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


# tests/test_cli.py
from pathlib import Path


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


def test_budget_command_saves_in_app_dir(fake_home, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["prog", "budget", "100"])
    main()

    budget_file = fake_home / ".spendwise" / "budget.json"
    assert budget_file.exists()
    assert json.loads(budget_file.read_text(encoding="utf-8")) == {"budget": 100.0}


def test_budget_command_does_not_overwrite_expenses(fake_home, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["prog", "add", "5", "food", "lunch"])
    main()
    monkeypatch.setattr(sys, "argv", ["prog", "budget", "100"])
    main()

    expenses_file = fake_home / ".spendwise" / "expenses.json"
    saved = json.loads(expenses_file.read_text(encoding="utf-8"))
    assert len(saved) == 1
    assert saved[0]["category"] == "food"


def test_budget_command_does_not_write_to_current_folder(
    fake_home, monkeypatch, tmp_path
):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    monkeypatch.setattr(sys, "argv", ["prog", "budget", "100"])
    main()

    assert not (work / "budget.json").exists()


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
