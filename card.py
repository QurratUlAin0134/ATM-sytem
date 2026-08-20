"""
Card class.

Represents a physical ATM card. A card is linked to one primary account
but authentication happens at the card level: 3 wrong PIN attempts blocks
the *card* (not necessarily the account), matching section 3 of the spec.
"""

import random
from datetime import date


class CardStatus:
    ACTIVE = "ACTIVE"
    BLOCKED = "BLOCKED"


class Card:
    MAX_PIN_ATTEMPTS = 3

    def __init__(self, customer, primary_account, pin: str, expiry_years: int = 5):
        self._card_number = self._generate_card_number()
        self._customer = customer
        self._primary_account = primary_account
        self.__pin = pin
        self._status = CardStatus.ACTIVE
        self._failed_attempts = 0
        self._expiry_year = date.today().year + expiry_years

    @staticmethod
    def _generate_card_number():
        return "-".join(f"{random.randint(0, 9999):04d}" for _ in range(4))

    @property
    def card_number(self):
        return self._card_number

    @property
    def customer(self):
        return self._customer

    @property
    def primary_account(self):
        return self._primary_account

    @property
    def status(self):
        return self._status

    @property
    def failed_attempts(self):
        return self._failed_attempts

    def is_blocked(self) -> bool:
        return self._status == CardStatus.BLOCKED

    def is_expired(self) -> bool:
        return date.today().year > self._expiry_year

    def validate_pin(self, pin: str) -> bool:
        """
        Returns True on correct PIN (and resets attempt counter).
        Returns False on incorrect PIN and increments the attempt counter,
        blocking the card once MAX_PIN_ATTEMPTS is reached.
        """
        if self.is_blocked():
            return False

        if pin == self.__pin:
            self._failed_attempts = 0
            return True

        self._failed_attempts += 1
        if self._failed_attempts >= self.MAX_PIN_ATTEMPTS:
            self._status = CardStatus.BLOCKED
        return False

    def block(self):
        self._status = CardStatus.BLOCKED

    def __repr__(self):
        return f"<Card {self._card_number} status={self._status}>"
