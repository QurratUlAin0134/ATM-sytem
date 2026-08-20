"""Customer class — holds identity info, ATM cards and bank accounts."""

from itertools import count


class Customer:
    _id_counter = count(1)

    def __init__(self, name: str, contact: str):
        self._customer_id = f"CUST-{next(Customer._id_counter):04d}"
        self._name = name
        self._contact = contact          # phone/email
        self._cards: list = []
        self._accounts: list = []

    @property
    def customer_id(self):
        return self._customer_id

    @property
    def name(self):
        return self._name

    @property
    def contact(self):
        return self._contact

    @property
    def cards(self):
        return list(self._cards)

    @property
    def accounts(self):
        return list(self._accounts)

    def add_account(self, account):
        self._accounts.append(account)

    def add_card(self, card):
        self._cards.append(card)

    def get_account(self, account_number: str):
        for acc in self._accounts:
            if acc.account_number == account_number:
                return acc
        return None

    def __repr__(self):
        return f"<Customer {self._customer_id} {self._name}>"
