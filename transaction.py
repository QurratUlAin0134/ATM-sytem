"""
Transaction class hierarchy.

Transaction is an abstract base class (ABC) — every kind of transaction
shares an id, amount, timestamp, account and status, but the way it is
described/displayed differs per subtype. That varying behaviour is what
demonstrates polymorphism (see `describe()` / `signed_amount()`).
"""

from abc import ABC, abstractmethod
from datetime import datetime
from itertools import count


class TransactionStatus:
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    PENDING = "PENDING"


class Transaction(ABC):
    """Abstract base class for all transaction types."""

    _id_counter = count(1001)  # generates TXN-1001, TXN-1002, ...

    def __init__(self, account, amount: float, fee: float = 0.0):
        self._transaction_id = f"TXN-{next(Transaction._id_counter)}"
        self._amount = amount
        self._fee = fee
        self._timestamp = datetime.now()
        self._account = account
        self._status = TransactionStatus.PENDING

    # ---- Encapsulated read-only properties ----
    @property
    def transaction_id(self):
        return self._transaction_id

    @property
    def amount(self):
        return self._amount

    @property
    def fee(self):
        return self._fee

    @property
    def timestamp(self):
        return self._timestamp

    @property
    def account(self):
        return self._account

    @property
    def status(self):
        return self._status

    def mark_success(self):
        self._status = TransactionStatus.SUCCESS

    def mark_failed(self):
        self._status = TransactionStatus.FAILED

    @abstractmethod
    def signed_amount(self) -> float:
        """Return the amount signed appropriately (+credit / -debit)."""
        raise NotImplementedError

    @abstractmethod
    def type_label(self) -> str:
        """Short label used for display, e.g. 'DEPOSIT'."""
        raise NotImplementedError

    def describe(self) -> str:
        """Polymorphic one-line description used by mini statements."""
        sign = "+" if self.signed_amount() >= 0 else "-"
        return (
            f"{self.timestamp.strftime('%d-%b'):<8} "
            f"{self.type_label():<12} "
            f"{sign}{abs(self.signed_amount()):,.0f}"
        )

    def __str__(self):
        return f"{self.transaction_id} | {self.type_label()} | " \
               f"{'+' if self.signed_amount() >= 0 else ''}{self.signed_amount():,.0f}"


class DepositTransaction(Transaction):
    def signed_amount(self) -> float:
        return self._amount

    def type_label(self) -> str:
        return "DEPOSIT"


class WithdrawalTransaction(Transaction):
    def signed_amount(self) -> float:
        return -(self._amount + self._fee)

    def type_label(self) -> str:
        return "WITHDRAWAL"


class TransferTransaction(Transaction):
    """
    A transfer is recorded twice — once against the sender account
    (debit) and once against the receiver account (credit). `is_debit`
    controls which side this particular record represents.
    """

    def __init__(self, account, amount: float, counterparty_account_number: str,
                 is_debit: bool, fee: float = 0.0):
        super().__init__(account, amount, fee)
        self._counterparty = counterparty_account_number
        self._is_debit = is_debit

    @property
    def counterparty(self):
        return self._counterparty

    @property
    def is_debit(self):
        return self._is_debit

    def signed_amount(self) -> float:
        if self._is_debit:
            return -(self._amount + self._fee)
        return self._amount

    def type_label(self) -> str:
        return "TRANSFER"
