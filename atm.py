"""
ATM class.

Combines:
  - Cash/denomination management (section 12)
  - Card + PIN authentication with 3-attempt lockout (section 3)
  - The menu-driven operations that delegate to Account/Bank (section 4-7)
"""

from exceptions import (
    CardBlockedError,
    InvalidPINError,
    InsufficientATMFundsError,
    DenominationError,
    InvalidAmountError,
)


class ATM:
    def __init__(self, bank, cash_inventory: dict = None):
        """
        cash_inventory: e.g. {500: 20, 1000: 30, 5000: 10}
        """
        self._bank = bank
        self._cash = dict(cash_inventory or {500: 20, 1000: 30, 5000: 10})
        self._authenticated_card = None
        self._active_account = None

    # ------------------------------------------------------------------
    # Cash management
    # ------------------------------------------------------------------
    @property
    def total_cash(self) -> float:
        return sum(denom * count for denom, count in self._cash.items())

    def cash_summary(self) -> str:
        lines = [f"ATM\n├── Total Cash: Rs. {self.total_cash:,.0f}"]
        denoms = sorted(self._cash.keys())
        for i, d in enumerate(denoms):
            prefix = "└──" if i == len(denoms) - 1 else "├──"
            lines.append(f"{prefix} {d} notes: {self._cash[d]}")
        return "\n".join(lines)

    def _find_combination(self, amount: float):
        """
        Determine whether `amount` can be dispensed exactly using the
        currently available notes, preferring larger denominations first.
        Returns a dict {denom: count_used} or None if impossible.
        Implemented as a bounded search (denominations are few, so this
        is cheap) rather than a naive greedy pass, since greedy can fail
        to find a valid combination that actually exists.
        """
        denoms = sorted(self._cash.keys(), reverse=True)

        def backtrack(i, remaining, used):
            if remaining == 0:
                return dict(used)
            if i >= len(denoms):
                return None
            denom = denoms[i]
            max_usable = min(self._cash[denom], remaining // denom)
            for use in range(max_usable, -1, -1):
                used[denom] = use
                result = backtrack(i + 1, remaining - use * denom, used)
                if result is not None:
                    return result
                del used[denom]
            return None

        return backtrack(0, int(amount), {})

    def can_dispense(self, amount: float) -> bool:
        return self._find_combination(amount) is not None

    def dispense(self, amount: float) -> dict:
        if amount > self.total_cash:
            raise InsufficientATMFundsError(
                "ATM has insufficient cash. Please try another amount."
            )
        combo = self._find_combination(amount)
        if combo is None:
            raise DenominationError(
                "ATM cannot dispense this exact amount with available "
                "denominations. Please try another amount."
            )
        for denom, count in combo.items():
            self._cash[denom] -= count
        return combo

    def restock(self, denom: int, count: int):
        self._cash[denom] = self._cash.get(denom, 0) + count

    # ------------------------------------------------------------------
    # Authentication (Insert Card -> Enter PIN -> Validate Card ->
    # Validate PIN -> ATM Menu)
    # ------------------------------------------------------------------
    def insert_card(self, card):
        if card.is_blocked():
            raise CardBlockedError("This card is blocked. Please contact your bank.")
        if card.is_expired():
            raise CardBlockedError("This card has expired.")
        self._authenticated_card = None
        self._active_account = None
        self._pending_card = card
        return True

    def enter_pin(self, pin: str):
        card = getattr(self, "_pending_card", None)
        if card is None:
            raise CardBlockedError("No card inserted.")

        if card.validate_pin(pin):
            self._authenticated_card = card
            self._active_account = card.primary_account
            return True

        if card.is_blocked():
            raise CardBlockedError(
                "Maximum PIN attempts exceeded. Card is now BLOCKED."
            )
        remaining = card.MAX_PIN_ATTEMPTS - card.failed_attempts
        raise InvalidPINError(f"Incorrect PIN. {remaining} attempt(s) remaining.")

    def switch_account(self, account):
        """Let an authenticated customer choose among their multiple accounts."""
        self._active_account = account

    def logout(self):
        self._authenticated_card = None
        self._active_account = None
        self._pending_card = None

    @property
    def active_account(self):
        return self._active_account

    @property
    def authenticated_card(self):
        return self._authenticated_card

    # ------------------------------------------------------------------
    # Menu operations
    # ------------------------------------------------------------------
    def check_balance(self, pin: str) -> float:
        return self._active_account.check_balance(pin)

    def deposit(self, amount: float):
        return self._active_account.deposit(amount)

    def withdraw(self, amount: float):
        """
        Full withdrawal flow per section 5:
        1. account active?  2. amount valid? 3. sufficient balance?
        4. daily limit ok?  (all checked inside Account.withdraw)
        5. ATM has enough cash?  6. denominations available?
        """
        if amount > self.total_cash:
            raise InsufficientATMFundsError(
                "ATM has insufficient cash. Please try another amount."
            )
        if not self.can_dispense(amount):
            raise DenominationError(
                "ATM cannot dispense this exact amount with available "
                "denominations. Please try another amount."
            )
        # Account-level validation happens first inside withdraw(); if it
        # raises, no cash has been touched yet.
        txn = self._active_account.withdraw(amount)
        self.dispense(amount)
        return txn

    def transfer(self, receiver_account_number: str, amount: float):
        return self._bank.transfer(
            self._active_account.account_number, receiver_account_number, amount
        )

    def change_pin(self, old_pin: str, new_pin: str):
        return self._active_account.change_pin(old_pin, new_pin)

    def mini_statement(self):
        return self._active_account.mini_statement(5)
