import argparse
import datetime
import sys
from math import isinf, isnan
from pathlib import Path

from spendwise.models import Expense
from spendwise.reports import (
    budget_used_percent,
    filter_expenses,
    total_for_month,
)
from spendwise.storage import (
    CorruptFileError,
    add_expense,
    default_db_path,
    delete_expense,
    export_csv,
    get_budget,
    get_expenses,
    set_budget,
)


def print_table(expenses: list[Expense]) -> None:
    if not expenses:
        print("The list is currently empty")
    else:
        print("-" * 55)
        print(f"{'ID':<5} {'Date':<13} {'Amount':<8} {'Category':<12} {'Note':<20}")
        print("-" * 55)
        for exp in expenses:
            print(
                f"{exp.id:<5} {exp.date:<13} {exp.amount:<8.2f} {exp.category:<12} {exp.note:<20}"
            )
        print("-" * 55)


def amount_arg(value) -> float:
    try:
        value = float(value)
        if value <= 0:
            raise argparse.ArgumentTypeError("Please insert a positive number")
        if isinf(value) or isnan(value):
            raise argparse.ArgumentTypeError("Value cannot be inf or NaN!")
        return value
    except ValueError:
        raise argparse.ArgumentTypeError("Please insert a number!")


def category_arg(value: str) -> str:
    value = value.strip()
    if value == "":
        raise argparse.ArgumentTypeError("Please enter a category!")
    return value


def month_arg(value: str) -> str:
    try:
        datetime.datetime.strptime(value, "%Y-%m")
    except ValueError:
        raise argparse.ArgumentTypeError("Please enter a valid date!")
    return str(value)


def id_arg(value) -> int:
    try:
        value = int(value)
        if value <= 0:
            raise argparse.ArgumentTypeError("Please enter a positive id!")
        return value
    except ValueError:
        raise argparse.ArgumentTypeError("Please enter an id!")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="spendwise")
    sub = parser.add_subparsers(dest="command", required=True)

    a = sub.add_parser("add", help="add an expense")
    a.add_argument("amount", type=amount_arg)
    a.add_argument("category", type=category_arg)
    a.add_argument("note", nargs="?", default="")
    p = sub.add_parser("list", help="show all expenses")
    p.add_argument("--category")
    p.add_argument("--month", type=month_arg)
    s = sub.add_parser("summary", help="summarise budget spent for the month given")
    s.add_argument(
        "--month", default=datetime.date.today().strftime("%Y-%m"), type=month_arg
    )
    d = sub.add_parser("delete", help="delete an expense")
    d.add_argument("id", type=id_arg)
    b = sub.add_parser("budget", help="add a monthly budget")
    b.add_argument("amount", type=amount_arg, help="add a monthly budget")
    e = sub.add_parser("export", help="export data")
    e.add_argument("--csv", required=True, type=Path, metavar="FILE")
    e.add_argument("--category")
    e.add_argument("--month", type=month_arg)
    return parser


def main() -> None:
    db = default_db_path()
    parser = build_parser()
    args = parser.parse_args()
    try:
        expenses = get_expenses(db)
    except CorruptFileError as e:
        print(
            "The database has been corrupted, converting it into backup located at",
            e.args[0],
            file=sys.stderr,
        )
        print("A new file with the same name will be created for storage")
        expenses = []

    if args.command == "list":
        shown = filter_expenses(expenses, args.category, args.month)
        return print_table(shown)

    if args.command == "add":
        new_expense = add_expense(
            db,
            date=datetime.date.today().isoformat(),
            amount=args.amount,
            category=args.category,
            note=args.note,
        )
        print(
            f"Added expense #{new_expense.id}: ${new_expense.amount:.2f} ({new_expense.category}) on {new_expense.date}"
        )
        budget = get_budget(db)

        month = datetime.date.today().strftime("%Y-%m")
        month_total = total_for_month(get_expenses(db), month)

        if budget is not None:
            used = budget_used_percent(month_total, budget)
            if 100 > used >= 80:
                print("Warning! Your budget has exceeded 80%!")
            elif used >= 100:
                print("Alert! You have reached your budget limit!")
        return

    if args.command == "summary":
        month = args.month
        month_exp = filter_expenses(expenses, month=month)
        if not month_exp:
            print("There are no logs for this month.")
            return

        month_total = total_for_month(month_exp, month)
        total_line = f"{'Total':<12} ${month_total:>8.2f}"

        budget = get_budget(db)

        warning = ""
        if budget is not None:
            used = budget_used_percent(month_total, budget)
            total_line += f" (budget ${budget:.2f}, {used:.0f}% used)"
            if 100 > used >= 80:
                warning = "Warning! Your budget has exceeded 80%!"
            elif used >= 100:
                warning = "Alert! You have reached your budget limit!"

        print(total_line)
        if warning:
            print(warning)
        return

    if args.command == "delete":
        try:
            delete_expense(db, args.id)
            print("Expense has been successfully deleted")
            return
        except ValueError:
            print(
                "A ValueError has been raised. No such id exists or expenses list is empty",
                file=sys.stderr,
            )
            sys.exit(1)

    if args.command == "budget":
        amount = args.amount
        set_budget(db, amount)
        print(f"Monthly budget set to ${amount:.2f}")
        return

    if args.command == "export":
        try:
            show = filter_expenses(expenses, args.category, args.month)
            export_csv(show, args.csv)
            print(f"Exported {len(show)} to {args.csv}")
        except OSError as err:
            print(f"An error occurred!: {err}")
            sys.exit(1)
        return


if __name__ == "__main__":
    main()
