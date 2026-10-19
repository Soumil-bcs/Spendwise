from spendwise.cli import month_arg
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
