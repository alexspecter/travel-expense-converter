import os, sys, requests, json, sqlite3, csv
from dotenv import load_dotenv
from tabulate import tabulate

#loading API key safely from .env 
load_dotenv()
key = os.getenv("API_KEY")

# setting name for the database
DB_NAME = "travel_transactions.db"

class User:
    def __init__(self, username, home_currency, id=None):
        self.id = id
        self.username = username
        self.home_currency = home_currency

    def __str__(self):
        return f"User: {self.username}, Home Currency: {self.home_currency}"
    
    def save(self):
        with sqlite3.connect(f"{DB_NAME}") as db:
            cursor = db.cursor()
            cursor.execute("INSERT INTO users (username, home_currency) VALUES (?, ?)", (self.username, self.home_currency,))
            db.commit()
            self.id = cursor.lastrowid

    @classmethod
    def search(cls, username):
        with sqlite3.connect(f"{DB_NAME}") as db:
            cursor = db.cursor()
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            result = cursor.fetchone()
            if result:
                return cls(id=result[0], username=result[1], home_currency=result[2])
            else:
                return None
    

class Transaction:
    def __init__ (self, user_id, base_currency, travel_currency, travel_amount,base_amount = None, rate = None, id=None,):
        self.user_id = user_id
        self.base_currency = base_currency
        self.base_amount = base_amount
        self.travel_currency = travel_currency
        self.travel_amount = travel_amount
        self.rate = rate
        self.id = id


# converts the amount of travel currency spent into the user's home currency and records it to the transaction instance     
    def convert(self, info):
        amount = self.travel_amount
        base_currency = self.base_currency
        travel_currency = self.travel_currency
        self.rate = float(info[travel_currency])
        self.base_amount = (amount / self.rate)
    
    def create(self):
        with sqlite3.connect(f"{DB_NAME}") as db:
            cursor = db.cursor()
            cursor.execute("INSERT INTO transactions (user_id, base_amount, base_currency, travel_amount, travel_currency, conversion_rate) VALUES (?, ?, ?, ?, ?, ?)", (self.user_id, self.base_amount, self.base_currency, self.travel_amount, self.travel_currency, self.rate,))
            db.commit()
            self.id = cursor.lastrowid

def main():
    create_db()
    user = login()
    print(f"Welcome {user.username}")
    info = get_info(user.home_currency)
    while True:
        mode = input("Input: | '1' add a new transaction | '2' view history | '3' export to csv | '4' search exchange rate | '5' view all exchange rates | '6' convert one currency to another | '7' exit app |\nInput: ")
        if mode == "1":
            print("how much did you spend and which currency? (example: 100 THB)")
            while True:
                transaction_info = input("Input: ")
                if transaction_manager(user, info, transaction_info):
                    break
        elif mode == "2":
            view_history(user)
        elif mode == "3":
            export_csv(user)
        elif mode == "4":
            print("What currency data would you like to see? (Ex. CAD)")
            while True:
                search = input("Input: ").upper().strip()
                if quick_convert(user, search, info):
                    break
        elif mode == "5":  
            rate_view(user, info)
        elif mode == "6":
            print(f"What would you like to convert? (Ex. '100 THB to USD')")
            while True:
                to_convert = input("Input: ")
                conversion_statement = conversion(info, to_convert)
                if conversion_statement:
                    print(conversion_statement)
                    break
        elif mode == "7":  
            sys.exit("Have a nice day! Closing App")
        else:
            print("Invalid Input: Please input '1', '2', '3', '4', '5', '6', '7'\n")

# quickly finds and presents exchange rates 
def quick_convert(user, search, info):
    if validate_currency(info, search):
        rate = info[f"{search}"]
        merged = {f"{search}": f"{rate}"}
        rate_view(user, merged)
        return True

# checks if user is present in database and then allows for creation of new accounts 
def login():
    while True:
        name = input("Please Input Username: ")
        user = User.search(name)
        if user:
            print(f"User Found! Loading {name}")
            return user
        else:
            print("No user found...")
            while True:
                create_question = input("Would you like to create a new account?\n 'yes' or 'no'?: ").lower().strip()
                if create_question in ["y", "yes"]:
                    home_currency = get_home_currency()
                    new_user = User(username = name, home_currency=home_currency)
                    new_user.save()
                    return new_user
                elif create_question in ["n", "no"]:
                    break
                else:
                    print("Invalid Input. Please input either 'yes' or 'no'")

# exports a list of all the transactions associated with the user to csv
def export_csv(user):
    info = generate_report(user)
    if info == "n/a":
        return
    else:
        filename = f"{user.username}_report.csv"
        with open(filename, mode="w") as file:
            writer = csv.writer(file)
            writer.writerow(["Amount Spent", "Currency Type", f"Converted Amount({user.home_currency})", "Exchange Rate"])
            for row in info:
                rounded_row = [round(row[0], 2), row[1], round(row[2], 2), round(row[3], 4)]
                writer.writerow(rounded_row)
        print(f"\n{filename} generated\n")

# converts one currency into another currency
def conversion(info, to_convert):
        try:
            to_convert = to_convert.upper().lstrip().rstrip()
            amount, base, _, target = to_convert.split()
            if validate_currency(info, base) and validate_currency(info, target):
                target_rate = float(info[target])
                base_rate = float(info[base])
                converted_amount = round((float(amount)/base_rate * target_rate), 2)
                conversion_statement = (f"\n{amount} {base} is {converted_amount:,.2f} in {target}\n")
                return conversion_statement 
            return False 
        except ValueError: 
            print("Invalid Input. Please use the format: 'Amount' 'Base Currency' 'to' 'Target Currency'")
            print("Ex. '100 THB to USD')")
            return False


# takes the report and makes it easier to read with tabulate
def view_history(user):
    info = generate_report(user)
    if info == "n/a":
        return
    else:
        total = round(calculate_total(info), 2)
        print("")
        print(tabulate(info, headers=["Amount Spent", "Currency Type", f"Converted Amount({user.home_currency})", "Exchange Rate"], floatfmt=(",.2f", None, ",.2f", ".4f")))
        print("-" * 72)
        print(f" Total Spent: ${total} in {user.home_currency} \n")

# creates a rate table using tabulate to make data easter to read for user
def rate_view(user,rates):
    print(tabulate(rates.items(), headers=["Currency", f"Rate to {user.home_currency}"], tablefmt="grid", floatfmt=(None, ".4f")))

# generates a report of all the transactions assosiated with the user
def generate_report(user):
    with sqlite3.connect(f"{DB_NAME}") as db:
        cursor = db.cursor()
        cursor.execute("SELECT travel_amount, travel_currency, base_amount, conversion_rate FROM transactions WHERE user_id = ?", (user.id,))
        info = cursor.fetchall()
    if info == []:
        print(f"\nNo transactions recorded for {user.username} yet!\n")
        return "n/a"
    else:
        return info

# calculates the total amount of money spend in users home currency, ignoring the number of travel currency spent
def calculate_total(numbers):
    total = 0
    for row in numbers:
        total = row[2] + total
    return total 

# creates new transactions and saves them to the database
def transaction_manager(user, info, transaction_info):
        try: 
            transaction_info = transaction_info.upper().strip()
            amount, currency = transaction_info.split()
            amount = float(amount)
            if validate_currency(info, currency):
                transaction = Transaction(user_id=user.id, travel_amount = amount, base_currency = user.home_currency, travel_currency = currency)
                transaction.convert(info)
                transaction.create()
                amount_spent = round(transaction.base_amount, 2)
                print(f"\nTransaction Successfully Recorded!\nYou spent ${amount_spent:,.2f} {user.home_currency}\n")
                return True
            return False
        except ValueError: 
            print("Please use the format: 'Amount' 'Currency'")
            print("Ex. 100 USD")
            return False
    
# prompts user for their home currency
def get_home_currency():
    info = get_info("USD")
    while True:
        home_currency = input("What is your home currency: ").upper().strip()
        if validate_currency(info, home_currency):
            return home_currency

# sends a request to exchange rate api and retrieves data using the users home currency and API key
def get_info(currency):
    try:
        data = requests.get(f"https://v6.exchangerate-api.com/v6/{key}/latest/{currency}")
        exchange_info = data.json()["conversion_rates"]
        return exchange_info
    except KeyError:
        sys.exit("\nInvalid API Key. Please visit https://www.exchangerate-api.com to get a free API key and copy it into a .env file in your workspace. Then try again!")
    except requests.exceptions.ConnectionError:
        sys.exit("Please connect to the internet and try again")

# validates the currency by checking to see if the key exists in the dict object that get info passes to main upon program startup
def validate_currency(info, c):
    if c in info:
        return True
    else: 
        print("Invalid Currency")
        return False

# creates database for users and for transactions 
def create_db():
    with sqlite3.connect(f"{DB_NAME}") as db:
        cursor = db.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, home_currency TEXT)")
        cursor.execute("CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, base_amount REAL, base_currency TEXT, travel_amount REAL, travel_currency TEXT, conversion_rate REAL, FOREIGN KEY (user_id) REFERENCES users (id))")

if __name__ == "__main__":
    main()