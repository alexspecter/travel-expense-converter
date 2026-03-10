import os, requests, json, sqlite3, csv
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("API_KEY")

class User:
    def __init__(self, home_currency,):
        ...
class Transaction:
    def __init__ (self, base_currency, travel_currency, amount):
        ...


def main():
    home_currency = get_home_currency()
    data = get_info(home_currency)
    tc = get_travel_currency()
    amount = int(input(f"How much {home_currency} to convert to {tc}?"))
    new_amount, new_travel = convert(amount, data, tc)



def get_home_currency():
    while True:
        home_currency = input("What is your home currency: ").upper().strip()
        if validate_currency(home_currency):
            return home_currency
        print("Invalid Currency")


def get_info(currency):
   data = requests.get(f"https://v6.exchangerate-api.com/v6/{key}/latest/{currency}")
   exchange_info = data.json()["conversion_rates"]
   return exchange_info


def validate_currency(c):
    with open ("supported.csv", mode="r") as file:
        reader = csv.reader(file)
        for row in reader:
            if c == row[0]:
                return True
        return False

def get_travel_currency():
        while True:
            travel_currency = input("What is your travel currency").upper().strip()
            if validate_currency(home_currency):
                return home_currency
        print("Invalid Currency")


def convert(a, d, t):
    ...


if __name__ == "__main__":
    main()