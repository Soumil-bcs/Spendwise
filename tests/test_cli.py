from spendwise.cli import month_arg, amount_arg, category_arg, id_arg
import pytest
import argparse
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

