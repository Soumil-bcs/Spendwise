import datetime
import math
import json
from pathlib import Path

expenses = []

def corrupted_file():
    original = Path("expenses.json")
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = original.with_name(f"{original.stem}-{stamp}.json.bak")
    original.replace(backup)
    print(f"The original file has been corrupted, it is now a .bak file in {backup}")
    print("A new file will be used to save from this current process")


try:
    with open("expenses.json", 'r') as f:
        data = json.load(f)
    if not isinstance(data, list):
        corrupted_file()   
    else:
        expenses = data
except FileNotFoundError:
    pass
except json.JSONDecodeError:
    corrupted_file()
    
    
  

count = len(expenses)
while True:
    print("1) Add  2) Show list  3) Quit")
    choice = input("> ")

    if choice == "1":
        while True:
            try:
                amount = float(input("Enter Amount cost: "))
                if amount<=0:
                    print("You must enter a positive value")
                    continue
                elif math.isnan(amount) or math.isinf(amount):
                    print("Cannot be NaN or inf")
                    continue
                else:
                    break
            except ValueError:
                print("Please input a valid amount")
        
        while True:
            category = input("Enter the category: ").strip()
            if not category:
                print("Please enter something")
            else:
                break
        
        
            
            
        special_note = input("Any special notes?: ")
        
        new_input = {
            "id": count+1,
            "date": datetime.date.today().isoformat(),
            "amount": amount,
            "category": category,
            "note": special_note 
            }
        
        expenses.append(new_input)
        with open("expenses.json", "w") as f:
            json.dump(expenses, f)
        
        count += 1
    
    elif choice == "2":
        if not expenses:
            print("The list is currently empty")
        else:
            print("-" * 55)
            print(f"{'ID':<5} {'Date':<13} {'Amount':<8} {'Category':<12} {'Note':<20}")
            print("-" * 55)
            for exp in expenses:
                print(f"{exp['id']:<5} {exp['date']:<13} {exp['amount']:<8.2f} {exp['category']:<12} {exp['note']:<20}")
            print("-" * 55)
            
    
    elif choice == "3":
        break
    
    else:
        print("Please pick 1, 2 or 3")




          




        
    

