"""OOP account hierarchy demonstrating abstraction, encapsulation, inheritance, and polymorphism."""

from abc import ABC, abstractmethod
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import List, Optional
import uuid

from banking.domain.exceptions import InsufficientFundsError, InvalidAmountError
from banking.domain.transaction import Transaction, TransactionType

TWO_PLACES = Decimal("0.01")


def normalize_amount(raw_amount: Decimal | int | float | str) -> Decimal:
    """Validate and normalize monetary amounts to 2 decimal places."""
    try:
        dec = Decimal(str(raw_amount)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError) as exc:
        raise InvalidAmountError("Amount must be a valid number.") from exc

    if dec <= Decimal("0.00"):
        raise InvalidAmountError("Amount must be greater than zero.")
    return dec


class BankAccount(ABC):
    """Abstract base class encapsulating account state, balance invariants, and ledger history."""

    def __init__(
        self,
        account_number: str,
        owner_name: str,
        username: str,
        initial_balance: Decimal = Decimal("0.00"),
        transactions: Optional[List[Transaction]] = None,
    ) -> None:
        if not owner_name or not owner_name.strip():
            raise ValueError("Owner name cannot be empty.")
        if not username or not username.strip():
            raise ValueError("Username cannot be empty.")

        self._account_number = account_number
        self._owner_name = owner_name.strip()
        self._username = username.strip().lower()
        self._balance = Decimal(str(initial_balance)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        self._transactions: List[Transaction] = list(transactions) if transactions else []

        if not self._transactions and self._balance > Decimal("0.00"):
            self._record_transaction(
                tx_type=TransactionType.ACCOUNT_OPENED,
                amount=self._balance,
                description="Opening balance",
            )

    @property
    def account_number(self) -> str:
        return self._account_number

    @property
    def owner_name(self) -> str:
        return self._owner_name

    @property
    def username(self) -> str:
        return self._username

    @property
    def balance(self) -> Decimal:
        return self._balance

    @property
    def transactions(self) -> List[Transaction]:
        """Return a shallow copy of transactions to preserve internal encapsulation."""
        return list(self._transactions)

    @property
    @abstractmethod
    def account_type(self) -> str:
        """Polymorphic account type identifier."""

    @abstractmethod
    def max_withdrawable_amount(self) -> Decimal:
        """Polymorphic rule defining maximum funds that can currently be withdrawn."""

    def deposit(self, amount: Decimal | int | float | str, description: str = "Deposit") -> Transaction:
        """Add funds to the account and record a deposit transaction."""
        clean_amount = normalize_amount(amount)
        self._balance = (self._balance + clean_amount).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        return self._record_transaction(
            tx_type=TransactionType.DEPOSIT,
            amount=clean_amount,
            description=description.strip() or "Deposit",
        )

    def withdraw(self, amount: Decimal | int | float | str, description: str = "Withdrawal") -> Transaction:
        """Withdraw funds if within polymorphic withdrawal limits."""
        clean_amount = normalize_amount(amount)
        if clean_amount > self.max_withdrawable_amount():
            raise InsufficientFundsError(
                f"Withdrawal of {clean_amount} exceeds available limit ({self.max_withdrawable_amount()}) "
                f"for {self.account_type}."
            )
        self._balance = (self._balance - clean_amount).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        return self._record_transaction(
            tx_type=TransactionType.WITHDRAWAL,
            amount=clean_amount,
            description=description.strip() or "Withdrawal",
        )

    def _record_transaction(
        self,
        tx_type: TransactionType,
        amount: Decimal,
        description: str,
    ) -> Transaction:
        tx = Transaction.create(
            transaction_id=f"TX-{uuid.uuid4().hex[:10].upper()}",
            account_number=self._account_number,
            tx_type=tx_type,
            amount=amount,
            balance_after=self._balance,
            description=description,
        )
        self._transactions.append(tx)
        return tx


class SavingsAccount(BankAccount):
    """Savings account enforcing a minimum balance floor."""

    DEFAULT_MIN_BALANCE = Decimal("50.00")

    def __init__(
        self,
        account_number: str,
        owner_name: str,
        username: str,
        initial_balance: Decimal = Decimal("100.00"),
        minimum_balance: Decimal = DEFAULT_MIN_BALANCE,
        transactions: Optional[List[Transaction]] = None,
    ) -> None:
        self._minimum_balance = Decimal(str(minimum_balance)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        super().__init__(
            account_number=account_number,
            owner_name=owner_name,
            username=username,
            initial_balance=initial_balance,
            transactions=transactions,
        )

    @property
    def account_type(self) -> str:
        return "SAVINGS"

    @property
    def minimum_balance(self) -> Decimal:
        return self._minimum_balance

    def max_withdrawable_amount(self) -> Decimal:
        available = self._balance - self._minimum_balance
        return available if available > Decimal("0.00") else Decimal("0.00")


class CheckingAccount(BankAccount):
    """Checking account allowing a pre-configured overdraft limit."""

    DEFAULT_OVERDRAFT_LIMIT = Decimal("250.00")

    def __init__(
        self,
        account_number: str,
        owner_name: str,
        username: str,
        initial_balance: Decimal = Decimal("0.00"),
        overdraft_limit: Decimal = DEFAULT_OVERDRAFT_LIMIT,
        transactions: Optional[List[Transaction]] = None,
    ) -> None:
        self._overdraft_limit = Decimal(str(overdraft_limit)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        super().__init__(
            account_number=account_number,
            owner_name=owner_name,
            username=username,
            initial_balance=initial_balance,
            transactions=transactions,
        )

    @property
    def account_type(self) -> str:
        return "CHECKING"

    @property
    def overdraft_limit(self) -> Decimal:
        return self._overdraft_limit

    def max_withdrawable_amount(self) -> Decimal:
        available = self._balance + self._overdraft_limit
        return available if available > Decimal("0.00") else Decimal("0.00")
