"""Domain-specific exceptions for the banking system."""


class BankingError(Exception):
    """Base exception for all banking domain and operation errors."""


class InvalidAmountError(BankingError):
    """Raised when a monetary amount is zero, negative, or non-numeric."""


class InsufficientFundsError(BankingError):
    """Raised when a withdrawal exceeds available balance or allowed overdraft."""


class AuthenticationError(BankingError):
    """Raised when login credentials are invalid or account lookup fails."""


class DuplicateAccountError(BankingError):
    """Raised when attempting to register a username that already exists."""
