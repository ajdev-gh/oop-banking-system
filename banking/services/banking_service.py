"""Application service orchestrating account registration, authentication, and banking operations."""

from decimal import Decimal
from typing import TYPE_CHECKING, List

from banking.domain.account import BankAccount, CheckingAccount, SavingsAccount
from banking.domain.transaction import Transaction
from banking.services.auth_service import PasswordHasher

if TYPE_CHECKING:
    from banking.persistence.repository import SqliteBankingRepository


class BankingService:
    """High-level use-case facade connecting domain accounts with SQLite persistence."""

    def __init__(self, repository: "SqliteBankingRepository") -> None:
        self._repo = repository

    @property
    def demo_credentials(self) -> tuple[str, str]:
        return (self._repo.DEMO_USERNAME, self._repo.DEMO_PASSWORD)

    def login(self, username: str, password: str) -> BankAccount:
        return self._repo.authenticate_and_load(username, password)

    def register_account(
        self,
        owner_name: str,
        username: str,
        password: str,
        account_type: str,
        initial_deposit: Decimal | int | float | str = Decimal("100.00"),
    ) -> BankAccount:
        normalized_type = account_type.strip().upper()
        account_number = self._repo.generate_next_account_number()
        password_hash = PasswordHasher.hash_password(password)
        amount_dec = Decimal(str(initial_deposit))

        if normalized_type == "SAVINGS":
            account: BankAccount = SavingsAccount(
                account_number=account_number,
                owner_name=owner_name,
                username=username,
                initial_balance=amount_dec,
            )
        elif normalized_type == "CHECKING":
            account = CheckingAccount(
                account_number=account_number,
                owner_name=owner_name,
                username=username,
                initial_balance=amount_dec,
            )
        else:
            raise ValueError("Account type must be either SAVINGS or CHECKING.")

        self._repo.create_account(account, password_hash)
        return self._repo.authenticate_and_load(username, password)

    def deposit(
        self,
        account: BankAccount,
        amount: Decimal | int | float | str,
        description: str = "Cash Deposit",
    ) -> Transaction:
        tx = account.deposit(amount, description=description)
        self._repo.save_account_state(account, [tx])
        return tx

    def withdraw(
        self,
        account: BankAccount,
        amount: Decimal | int | float | str,
        description: str = "ATM Withdrawal",
    ) -> Transaction:
        tx = account.withdraw(amount, description=description)
        self._repo.save_account_state(account, [tx])
        return tx

    def get_transaction_history(self, account: BankAccount) -> List[Transaction]:
        return self._repo.list_transactions(account.account_number)
