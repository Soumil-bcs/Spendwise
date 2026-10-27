import argparse
from pathlib import Path
from spendwise.storage import load_expenses, save_expenses, save_budget, load_budget, CorruptFileError
from spendwise.models import Expense
from spendwise.reports import filter_expenses, next_id, total_by_category, total_for_month, deletion
from math import isnan, isinf
import datetime
import sys





def print_table(expenses: list[Expense]) -> None:
    if not expenses:
        print("The list is currently empty")
    else:
        print("-" * 55)
        print(f"{'ID':<5} {'Date':<13} {'Amount':<8} {'Category':<12} {'Note':<20}")
        print("-" * 55)
        for exp in expenses:
            print(f"{exp.id:<5} {exp.date:<13} {exp.amount:<8.2f} {exp.category:<12} {exp.note:<20}")
        print("-" * 55)



def add_amount() -> float:
    while True:
        try:
            amount = float(input("Enter amount cost: "))
            if amount <= 0:
                print("You must enter a positive value")
                continue
            elif isnan(amount) or isinf(amount):
                print("Amount cannot be NaN or inf")
                continue
            else:
                return amount
        except ValueError:
            print("Please input a numerical amount")




def add_category() -> str:
    while True:   
        category = input("Enter the category: ").strip()
        if not category:
            print("Please don't leave this blank")
        else:
            return category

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
        parser = argparse.ArgumentParser(prog='spendwise')
        sub = parser.add_subparsers(dest="command", required=True)

        a = sub.add_parser("add", help="add an expense")
        a.add_argument("amount", type=amount_arg)
        a.add_argument("category", type=category_arg)
        a.add_argument("note", nargs="?", default="")
        p = sub.add_parser("list", help="show all expenses")
        p.add_argument("--category") 
        p.add_argument("--month", type=month_arg)
        s = sub.add_parser("summary", help="summarise budget spent for the month given")
        s.add_argument("--month", default=datetime.date.today().strftime('%Y-%m'), type=month_arg)
        d = sub.add_parser("delete", help="delete an expense")
        d.add_argument("id", type= id_arg)
        b = sub.add_parser("budget", help="add a monthly budget")
        b.add_argument("amount", type=amount_arg, help="add a monthly budget")
        return parser   


def main() -> None:
    path = Path("expenses.json")
    parser = build_parser()
    args = parser.parse_args()
    try:
        expenses = load_expenses(path)
    except CorruptFileError as e:
        print("Your save file has been corrupted, converting it into backup located at", e.args[0]) 
        print("A new file with the same name will be created for storage")
        expenses = []
    
    if args.command == 'list':
        shown = filter_expenses(expenses, args.category, args.month)
        return print_table(shown)
    
    if args.command == 'add':
        new_expense = Expense(
            id = next_id(expenses),
            date = datetime.date.today().isoformat(),
            amount = args.amount,
            category = args.category,
            note = args.note,
        )
        expenses.append(new_expense)
        save_expenses(expenses, path)
        print(f"Added expense #{new_expense.id}: ${new_expense.amount:.2f} ({new_expense.category}) on {new_expense.date}")
        return

    if args.command == 'summary':    
        month = args.month
        month_exp = filter_expenses(expenses, month=month)
        if not month_exp:
            print("There are no logs for this month.")
            return
        for category, total in total_by_category(month_exp).items():
            print(f"{category:<12} ${total:>8.2f}")
        print(f"{'Total':<12} ${total_for_month(month_exp, month):>8.2f}")
        return

    if args.command == 'delete':
        deletion_id = args.id
        try:
            expenses = deletion(deletion_id, expenses)
            save_expenses(expenses, path)
            print("Expense has been successfully deleted")
            return
        except ValueError:
            print("A ValueError has been raised. No such id exists or expenses list is empty", file=sys.stderr)
            sys.exit(1)


    if args.command == 'budget':
        amount = args.amount
        save_budget(amount)
        print(f"Monthly budget set to ${amount}")
        return

         
        
        

    
    while True:
        print("1) Add expense  2) Show list  3) Quit")
        choice = input("> ")
        
        if choice == "1":
            new_expense = Expense(
                id = next_id(expenses),
                date = datetime.date.today().isoformat(),
                amount = add_amount(),
                category = add_category(),
                note = input("Any special notes?: ")
            )
            
            expenses.append(new_expense)
            save_expenses(expenses, path)
        
        elif choice == "2":
            print_table(expenses)
        
        elif choice == "3":
            break
        
        else:
            print("Please pick 1, 2, or 3")
    
    
        
        

if __name__ == "__main__":
    main()