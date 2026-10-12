from pathlib import Path
from spendwise.storage import load_expenses, save_expenses, CorruptFileError
from spendwise.models import Expense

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


def main() -> None:
    path = Path("expenses.json")
    try:
        expenses = load_expenses(path)
    except CorruptFileError as e:
        print("Your save file has been corrupted, converting it into backup located at", e.args[0]) 
        print("A new file with the same name will be created for storage")
        expenses = []
    
    while True:
        print("1) Add expense  2) Show list  3) Quit")
        choice = input("> ")
        if choice == "1":
            pass
        elif choice == "2":
            print_table(expenses)
        elif choice == "3":
            break
        else:
            print("Please pick 1, 2, or 3")

if __name__ == "__main__":
    main()