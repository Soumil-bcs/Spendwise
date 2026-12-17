import argparse
import csv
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
