"""
Console-based ATM System — entry point.

Run:  python main.py

Demo credentials (printed at startup) let you try the system immediately
without needing a separate account-creation step.
"""

from bank import Bank
from atm import ATM
from exceptions import ATMError


def seed_demo_data(bank: Bank):
    """Creates a couple of demo customers/accounts/cards so the ATM is
    usable immediately."""
    alice = bank.register_customer("Alice Khan", "alice@example.com")
    alice_savings = bank.open_savings_account(alice, pin="1234", opening_balance=75000)
    alice_card = bank.issue_card(alice, alice_savings, pin="1234")

    bob = bank.register_customer("Bob Ahmed", "bob@example.com")
    bob_current = bank.open_current_account(bob, pin="4321", opening_balance=20000)
    bob_card = bank.issue_card(bob, bob_current, pin="4321")

    # Give Alice a second account + card to demonstrate "multiple accounts"
    alice_current = bank.open_current_account(alice, pin="1234", opening_balance=10000)
    bank.issue_card(alice, alice_current, pin="1234")

    return {
        "alice_card": alice_card,
        "bob_card": bob_card,
        "alice_savings": alice_savings,
        "bob_current": bob_current,
    }


def print_header(title: str):
    print(f"\n====== {title} ======")


def choose_account(atm: ATM):
    """If the authenticated customer has more than one account, let them pick."""
    customer = atm.authenticated_card.customer
    accounts = customer.accounts
    if len(accounts) <= 1:
        return
    print("\nYour accounts:")
    for i, acc in enumerate(accounts, 1):
        print(f"  {i}. {acc.__class__.__name__} - {acc.account_number}")
    choice = input(f"Choose account to use [1-{len(accounts)}] "
                    f"(Enter for default): ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(accounts):
        atm.switch_account(accounts[int(choice) - 1])


def authenticate(atm: ATM, bank: Bank) -> bool:
    print_header("ATM")
    card_number = input("Insert Card (enter card number): ").strip()
    card = bank.get_card(card_number)
    if card is None:
        print("Card not recognized by this bank.")
        return False

    try:
        atm.insert_card(card)
    except ATMError as e:
        print(f"Error: {e}")
        return False

    for _ in range(3):
        pin = input("Enter PIN: ").strip()
        try:
            atm.enter_pin(pin)
            print(f"\nWelcome, {card.customer.name}!")
            choose_account(atm)
            return True
        except ATMError as e:
            print(f"Error: {e}")
            if card.is_blocked():
                return False
    return False


def run_menu(atm: ATM):
    while True:
        acc = atm.active_account
        print_header("ATM MENU")
        print(f"Active Account: {acc.account_number} ({acc.__class__.__name__})")
        print("1. Check Balance")
        print("2. Deposit")
        print("3. Withdraw")
        print("4. Transfer Money")
        print("5. Change PIN")
        print("6. Mini Statement")
        print("7. Exit")
        choice = input("Choose an option: ").strip()

        try:
            if choice == "1":
                pin = input("Enter PIN to confirm: ").strip()
                balance = atm.check_balance(pin)
                print(f"\nCurrent Balance: Rs. {balance:,.0f}")

            elif choice == "2":
                amount = float(input("Amount to deposit: Rs. ").strip())
                txn = atm.deposit(amount)
                print(f"\nDeposit\n--------------------------------")
                print(f"Amount: Rs. {amount:,.0f}")
                print(f"Transaction ID: {txn.transaction_id}")
                print(f"New Balance: Rs. {acc.balance:,.0f}")

            elif choice == "3":
                amount = float(input("Amount to withdraw: Rs. ").strip())
                txn = atm.withdraw(amount)
                print(f"\nWithdrawal successful.")
                print(f"Transaction ID: {txn.transaction_id}")
                print(f"Fee charged: Rs. {txn.fee:,.0f}")
                print(f"New Balance: Rs. {acc.balance:,.0f}")

            elif choice == "4":
                receiver = input("Receiver account number: ").strip()
                amount = float(input("Amount to transfer: Rs. ").strip())
                debit_txn, _ = atm.transfer(receiver, amount)
                print(f"\nTransfer successful.")
                print(f"{acc.account_number} -> Rs. {acc.balance:,.0f}")
                print(f"Transaction ID: {debit_txn.transaction_id}")

            elif choice == "5":
                old_pin = input("Current PIN: ").strip()
                new_pin = input("New PIN (4 digits): ").strip()
                atm.change_pin(old_pin, new_pin)
                print("\nPIN changed successfully.")

            elif choice == "6":
                print("\n========== MINI STATEMENT ==========")
                print(f"Account: {acc.account_number}")
                print("Date     Type         Amount")
                print("------------------------------------")
                for txn in atm.mini_statement():
                    print(txn.describe())
                print(f"Current Balance: Rs. {acc.balance:,.0f}")

            elif choice == "7":
                print("\nThank you for using the ATM. Card ejected.")
                atm.logout()
                break

            else:
                print("Invalid option. Please choose 1-7.")

        except ATMError as e:
            print(f"\nError: {e}")
        except ValueError:
            print("\nError: Please enter a valid numeric amount.")


def main():
    bank = Bank("IUB National Bank")
    demo = seed_demo_data(bank)
    atm = ATM(bank, cash_inventory={500: 10, 1000: 20, 5000: 10})

    print("=" * 42)
    print(f" Welcome to {bank.name} ATM ")
    print("=" * 42)
    print(atm.cash_summary())
    print("\nDemo cards you can use:")
    print(f"  Alice (Savings, Rs.75,000): card={demo['alice_card'].card_number} pin=1234")
    print(f"  Bob   (Current, Rs.20,000): card={demo['bob_card'].card_number} pin=4321")
    print(f"  (Transfer target account example: {demo['bob_current'].account_number})")

    while True:
        if authenticate(atm, bank):
            run_menu(atm)

        again = input("\nAnother customer? (y/n): ").strip().lower()
        if again != "y":
            print("\nSession ended. Goodbye!")
            break


if __name__ == "__main__":
    main()
