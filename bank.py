"""Bank class — the central registry of customers, accounts and cards."""

from exceptions import InvalidAccountError, DuplicateAccountError
from customer import Customer
from card import Card
from account import SavingsAccount, CurrentAccount


class Bank:
    def __init__(self, name: str):
        self._name = name
        self._customers: dict = {}   # customer_id -> Customer
        self._accounts: dict = {}    # account_number -> Account
        self._cards: dict = {}       # card_number -> Card

    @property
    def name(self):
        return self._name

    # ------------------------------------------------------------------
    def register_customer(self, name: str, contact: str) -> Customer:
        customer = Customer(name, contact)
        self._customers[customer.customer_id] = customer
        return customer

    def open_savings_account(self, customer: Customer, pin: str,
                              opening_balance: float = 5000) -> SavingsAccount:
        account = SavingsAccount(customer, pin, opening_balance)
        self._register_account(account, customer)
        return account

    def open_current_account(self, customer: Customer, pin: str,
                              opening_balance: float = 0) -> CurrentAccount:
        account = CurrentAccount(customer, pin, opening_balance)
        self._register_account(account, customer)
        return account

    def _register_account(self, account, customer: Customer):
        if account.account_number in self._accounts:
            raise DuplicateAccountError("Account number already exists.")
        self._accounts[account.account_number] = account
        customer.add_account(account)

    def issue_card(self, customer: Customer, account, pin: str) -> Card:
        card = Card(customer, account, pin)
        self._cards[card.card_number] = card
        customer.add_card(card)
        return card

    # ------------------------------------------------------------------
    def get_account(self, account_number: str):
        account = self._accounts.get(account_number)
        if account is None:
            raise InvalidAccountError(f"Account {account_number} does not exist.")
        return account

    def get_card(self, card_number: str):
        return self._cards.get(card_number)

    def transfer(self, sender_account_number: str, receiver_account_number: str,
                  amount: float):
        """
        Orchestrates a transfer between two accounts owned by (possibly
        different customers within) this bank, creating a debit record
        on the sender and a credit record on the receiver.
        """
        if sender_account_number == receiver_account_number:
            from exceptions import InvalidAccountError as _E
            raise _E("Sender and receiver account cannot be the same.")

        sender = self.get_account(sender_account_number)
        receiver = self.get_account(receiver_account_number)

        if not receiver.is_active():
            from exceptions import AccountInactiveError
            raise AccountInactiveError("Receiver account is not active.")

        debit_txn = sender.transfer_out(amount, receiver)
        credit_txn = receiver.transfer_in(amount, sender)
        return debit_txn, credit_txn
