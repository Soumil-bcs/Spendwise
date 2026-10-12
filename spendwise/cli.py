from pathlib import Path
from spendwise.storage import load_expenses, save_expenses, CorruptFileError
from spendwise.models import Expense
from math import isnan, isinf
import datetime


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
            new_expense = Expense(
                id = len(expenses) + 1,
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