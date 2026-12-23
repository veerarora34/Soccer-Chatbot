def groceries():

    grocery_list = []

    userinput = input("To add an item press 1. To exit the application press 2. ")

    while userinput != "2":

        if userinput == "1": 
            addinput = input("What would you like to add? ")
            
            
        else:
            userinput = input("Please enter a valid input. To add an item press 1. To exit the aplication press 2.")

groceries()
