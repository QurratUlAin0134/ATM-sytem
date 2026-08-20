"""
Custom exception hierarchy for the ATM System.

Using specific exception types (instead of generic Exception/ValueError)
lets calling code catch and react to exact failure conditions, and makes
the business rules of the system explicit and self-documenting.
"""


class ATMError(Exception):
    """Base class for all ATM-system-specific errors."""
    pass


class InvalidPINError(ATMError):
    """Raised when an entered PIN does not match the account/card PIN."""
    pass


class CardBlockedError(ATMError):
    """Raised when a transaction is attempted using a blocked card."""
    pass


class InsufficientBalanceError(ATMError):
    """Raised when an account does not have enough balance for an operation."""
    pass


class InsufficientATMFundsError(ATMError):
    """Raised when the ATM machine itself does not have enough cash."""
    pass


class InvalidAmountError(ATMError):
    """Raised when an amount is zero, negative, or otherwise not valid."""
    pass


class AccountInactiveError(ATMError):
    """Raised when a transaction is attempted on a blocked/inactive account."""
    pass


class DailyLimitExceededError(ATMError):
    """Raised when a withdrawal/transfer would exceed the daily limit."""
    pass


class InvalidAccountError(ATMError):
    """Raised when an account number does not exist in the bank."""
    pass


class DenominationError(ATMError):
    """Raised when the requested cash amount cannot be dispensed with
    the ATM's current note denominations, even though enough total
    cash value is available."""
    pass


class DuplicateAccountError(ATMError):
    """Raised when trying to register an account number that already exists."""
    pass
