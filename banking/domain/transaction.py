"""Immutable transaction record model."""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum


class TransactionType(str, Enum):
    """Supported ledger entry types."""

    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"
    ACCOUNT_OPENED = "ACCOUNT_OPENED"


@dataclass(frozen=True)
class Transaction:
    """Represents a single ledger entry on a bank account."""

    transaction_id: str
    account_number: str
    tx_type: TransactionType
    amount: Decimal
    balance_after: Decimal
    description: str
    timestamp: datetime

    @staticmethod
    def create(
        transaction_id: str,
        account_number: str,
        tx_type: TransactionType,
        amount: Decimal,
        balance_after: Decimal,
        description: str,
    ) -> "Transaction":
        return Transaction(
            transaction_id=transaction_id,
            account_number=account_number,
            tx_type=tx_type,
            amount=amount.quantize(Decimal("0.01")),
            balance_after=balance_after.quantize(Decimal("0.01")),
            description=description,
            timestamp=datetime.now(timezone.utc),
        )
