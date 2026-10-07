import datetime
import math
expenses = []


count = 0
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
                elif math.isnan():
                    print("Cannot be NaN")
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
                date = datetime.date.today()
                break
        
        
            
            
        special_note = input("Any special notes?: ")
        
        new_input = {
            "id": count+1,
            "date": date.isoformat(),
            "amount": amount,
            "category": category,
            "note": special_note 
            }
        
        expenses.append(new_input)
        
        count += 1
    
    elif choice == "2":
        if not expenses:
            print("The list is currently empty")
        else:
            print("-"*20)
            for index, user in enumerate(expenses):
                for key, value in user.items():
                    print(f" {key.capitalize()}: {value}")
                print("-"*20)
                
            
    
    elif choice == "3":
        break
    
    else:
        print("Please pick 1, 2 or 3")




          




        
    

