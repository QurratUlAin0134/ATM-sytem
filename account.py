"""
Account class hierarchy.

Account is an abstract base class. It owns everything common to every
account (balance, PIN, status, transaction history, deposit/withdraw
mechanics, daily-limit bookkeeping) but delegates the *rules* that differ
per account type — minimum balance, withdrawal ceiling, overdraft — to
subclasses via abstract/overridable methods. This is the
inheritance + polymorphism + abstraction backbone of the assignment.
"""

from abc import ABC, abstractmethod
from datetime import date
from itertools import count

from exceptions import (
    InsufficientBalanceError,
    InvalidAmountError,
    AccountInactiveError,
    InvalidPINError,
    DailyLimitExceededError,
)
from transaction import DepositTransaction, WithdrawalTransaction, TransferTransaction


class AccountStatus:
    ACTIVE = "ACTIVE"
    BLOCKED = "BLOCKED"
    CLOSED = "CLOSED"


class Account(ABC):
    """Abstract base class for all bank accounts."""

    _number_counter = count(10002345)

    def __init__(self, account_holder, pin: str, opening_balance: float = 0.0):
        self._account_number = str(next(Account._number_counter))
        self._account_holder = account_holder      # Customer object
        self.__balance = opening_balance            # name-mangled -> "private"
        self.__pin = pin                             # name-mangled -> "private"
        self._status = AccountStatus.ACTIVE
        self._transaction_history: list = []

        # Daily limit tracking (resets automatically when the date changes)
        self._last_reset_date = date.today()
        self._withdrawn_today = 0.0
        self._transferred_today = 0.0

    # ------------------------------------------------------------------
    # Encapsulated read-only access. Balance and PIN can never be set
    # directly from outside the class (e.g. account.balance = -50000
    # is impossible) — they can only change via the controlled methods
    # below (deposit / withdraw / transfer / change_pin).
    # ------------------------------------------------------------------
    @property
    def account_number(self):
        return self._account_number

    @property
    def account_holder(self):
        return self._account_holder

    @property
    def balance(self):
        return self.__balance

    @property
    def status(self):
        return self._status

    @property
    def transaction_history(self):
        return list(self._transaction_history)  # return a copy, not the live list

    def is_active(self) -> bool:
        return self._status == AccountStatus.ACTIVE

    def block(self):
        self._status = AccountStatus.BLOCKED

    def unblock(self):
        self._status = AccountStatus.ACTIVE

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _verify_pin(self, pin: str):
        if pin != self.__pin:
            raise InvalidPINError("Incorrect account PIN.")

    def _ensure_active(self):
        if not self.is_active():
            raise AccountInactiveError(
                f"Account {self._account_number} is {self._status}. "
                f"Transactions are not allowed."
            )

    def _reset_daily_limits_if_new_day(self):
        if date.today() != self._last_reset_date:
            self._withdrawn_today = 0.0
            self._transferred_today = 0.0
            self._last_reset_date = date.today()

    def _record(self, txn):
        self._transaction_history.append(txn)

    # ------------------------------------------------------------------
    # Abstract behaviour that differs per account type (polymorphism)
    # ------------------------------------------------------------------
    @abstractmethod
    def calculate_withdrawal_limit(self) -> float:
        """Max amount that can be withdrawn in a single transaction."""
        raise NotImplementedError

    @abstractmethod
    def daily_withdrawal_limit(self) -> float:
        raise NotImplementedError

    @abstractmethod
    def daily_transfer_limit(self) -> float:
        raise NotImplementedError

    @abstractmethod
    def min_withdrawal(self) -> float:
        raise NotImplementedError

    @abstractmethod
    def withdrawal_fee(self) -> float:
        raise NotImplementedError

    @abstractmethod
    def transfer_fee(self) -> float:
        raise NotImplementedError

    def _available_for_withdrawal(self, amount: float) -> float:
        """
        Hook that lets subclasses decide how much of `amount` is actually
        allowed to leave the balance for (balance - amount) purposes.
        Overridden by CurrentAccount to allow dipping into overdraft.
        Default (SavingsAccount) simply enforces the minimum balance.
        """
        return self.__balance - amount

    # ------------------------------------------------------------------
    # Public, controlled operations
    # ------------------------------------------------------------------
    def deposit(self, amount: float) -> DepositTransaction:
        self._ensure_active()
        if amount <= 0:
            raise InvalidAmountError("Deposit amount must be positive.")

        self.__balance += amount
        txn = DepositTransaction(self, amount)
        txn.mark_success()
        self._record(txn)
        return txn

    def withdraw(self, amount: float) -> WithdrawalTransaction:
        self._ensure_active()
        self._reset_daily_limits_if_new_day()

        if amount <= 0:
            raise InvalidAmountError("Withdrawal amount must be positive.")
        if amount < self.min_withdrawal():
            raise InvalidAmountError(
                f"Minimum withdrawal is Rs. {self.min_withdrawal():,.0f}."
            )
        if amount > self.calculate_withdrawal_limit():
            raise InvalidAmountError(
                f"Maximum withdrawal per transaction is "
                f"Rs. {self.calculate_withdrawal_limit():,.0f}."
            )
        if self._withdrawn_today + amount > self.daily_withdrawal_limit():
            raise DailyLimitExceededError(
                f"Daily withdrawal limit of Rs. {self.daily_withdrawal_limit():,.0f} "
                f"would be exceeded."
            )

        fee = self.withdrawal_fee()
        remaining = self._available_for_withdrawal(amount + fee)
        if remaining < self._min_balance_after_withdrawal():
            raise InsufficientBalanceError("Insufficient balance for this withdrawal.")

        self.__balance -= (amount + fee)
        self._withdrawn_today += amount

        txn = WithdrawalTransaction(self, amount, fee=fee)
        txn.mark_success()
        self._record(txn)
        return txn

    def _min_balance_after_withdrawal(self) -> float:
        """Overridden where a minimum balance must be preserved."""
        return 0.0

    def transfer_out(self, amount: float, receiver: "Account") -> TransferTransaction:
        """Debit side of a transfer. Bank/ATM orchestrates crediting the receiver."""
        self._ensure_active()
        self._reset_daily_limits_if_new_day()

        if amount <= 0:
            raise InvalidAmountError("Transfer amount must be positive.")
        if self._transferred_today + amount > self.daily_transfer_limit():
            raise DailyLimitExceededError(
                f"Daily transfer limit of Rs. {self.daily_transfer_limit():,.0f} "
                f"would be exceeded."
            )

        fee = self.transfer_fee()
        remaining = self._available_for_withdrawal(amount + fee)
        if remaining < self._min_balance_after_withdrawal():
            raise InsufficientBalanceError("Insufficient balance for this transfer.")

        self.__balance -= (amount + fee)
        self._transferred_today += amount

        txn = TransferTransaction(self, amount, receiver.account_number,
                                   is_debit=True, fee=fee)
        txn.mark_success()
        self._record(txn)
        return txn

    def transfer_in(self, amount: float, sender: "Account") -> TransferTransaction:
        """Credit side of a transfer."""
        self.__balance += amount
        txn = TransferTransaction(self, amount, sender.account_number, is_debit=False)
        txn.mark_success()
        self._record(txn)
        return txn

    def check_balance(self, pin: str) -> float:
        self._verify_pin(pin)
        self._ensure_active()
        return self.__balance

    def change_pin(self, old_pin: str, new_pin: str):
        self._verify_pin(old_pin)
        if not (new_pin.isdigit() and len(new_pin) == 4):
            raise InvalidPINError("New PIN must be exactly 4 digits.")
        self.__pin = new_pin

    def verify_pin(self, pin: str) -> bool:
        """Public, non-raising PIN check used during ATM authentication."""
        return pin == self.__pin

    def mini_statement(self, count_last: int = 5):
        return list(self._transaction_history[-count_last:])[::-1]

    def __repr__(self):
        return (f"<{self.__class__.__name__} {self._account_number} "
                f"balance=Rs.{self.__balance:,.0f} status={self._status}>")


class SavingsAccount(Account):
    MIN_BALANCE = 5000
    PER_TXN_LIMIT = 50000
    DAILY_WITHDRAW_LIMIT = 100000
    DAILY_TRANSFER_LIMIT = 200000
    MIN_WITHDRAWAL = 500
    WITHDRAWAL_FEE = 50
    TRANSFER_FEE = 100

    def calculate_withdrawal_limit(self) -> float:
        return self.PER_TXN_LIMIT

    def daily_withdrawal_limit(self) -> float:
        return self.DAILY_WITHDRAW_LIMIT

    def daily_transfer_limit(self) -> float:
        return self.DAILY_TRANSFER_LIMIT

    def min_withdrawal(self) -> float:
        return self.MIN_WITHDRAWAL

    def withdrawal_fee(self) -> float:
        return self.WITHDRAWAL_FEE

    def transfer_fee(self) -> float:
        return self.TRANSFER_FEE

    def _min_balance_after_withdrawal(self) -> float:
        return self.MIN_BALANCE


class CurrentAccount(Account):
    OVERDRAFT_LIMIT = 50000
    PER_TXN_LIMIT = 75000          # different withdrawal rules than savings
    DAILY_WITHDRAW_LIMIT = 150000
    DAILY_TRANSFER_LIMIT = 300000
    MIN_WITHDRAWAL = 500
    WITHDRAWAL_FEE = 0             # e.g. no withdrawal fee for current accounts
    TRANSFER_FEE = 100

    def calculate_withdrawal_limit(self) -> float:
        return self.PER_TXN_LIMIT

    def daily_withdrawal_limit(self) -> float:
        return self.DAILY_WITHDRAW_LIMIT

    def daily_transfer_limit(self) -> float:
        return self.DAILY_TRANSFER_LIMIT

    def min_withdrawal(self) -> float:
        return self.MIN_WITHDRAWAL

    def withdrawal_fee(self) -> float:
        return self.WITHDRAWAL_FEE

    def transfer_fee(self) -> float:
        return self.TRANSFER_FEE

    def _min_balance_after_withdrawal(self) -> float:
        # Current accounts may dip into overdraft, i.e. go negative
        # down to -OVERDRAFT_LIMIT, instead of needing a positive minimum.
        return -self.OVERDRAFT_LIMIT
