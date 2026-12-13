"""Automated tests covering OOP behavior, password hashing, SQLite persistence, and banking workflows."""

from decimal import Decimal
import pytest

from banking.domain.account import CheckingAccount, SavingsAccount
from banking.domain.exceptions import (
    AuthenticationError,
    DuplicateAccountError,
    InsufficientFundsError,
    InvalidAmountError,
)
from banking.persistence.database import DatabaseManager
from banking.persistence.repository import SqliteBankingRepository
from banking.services.auth_service import PasswordHasher
from banking.services.banking_service import BankingService


@pytest.fixture()
def service(tmp_path):
    db_path = tmp_path / "test_banking.db"
    db_manager = DatabaseManager(db_path=db_path)
    repo = SqliteBankingRepository(db_manager)
    return BankingService(repo)


def test_demo_account_seeded_and_authenticates(service: BankingService):
    demo_user, demo_pass = service.demo_credentials
    acc = service.login(demo_user, demo_pass)
    assert acc.username == demo_user
    assert acc.balance == Decimal("1630.00")
    assert len(service.get_transaction_history(acc)) == 3


def test_wrong_password_raises_authentication_error(service: BankingService):
    demo_user, _ = service.demo_credentials
    with pytest.raises(AuthenticationError):
        service.login(demo_user, "WrongPassword")


def test_register_new_account_and_prevent_duplicates(service: BankingService):
    acc = service.register_account(
        owner_name="Jordan Lee",
        username="jlee",
        password="SecretPassword1",
        account_type="CHECKING",
        initial_deposit=Decimal("200.00"),
    )
    assert acc.account_type == "CHECKING"
    assert acc.balance == Decimal("200.00")

    with pytest.raises(DuplicateAccountError):
        service.register_account(
            owner_name="Jordan Two",
            username="jlee",
            password="SecretPassword2",
            account_type="SAVINGS",
            initial_deposit=Decimal("100.00"),
        )


def test_polymorphic_withdrawal_rules_savings_vs_checking(service: BankingService):
    savings = service.register_account(
        owner_name="Sam Savings",
        username="ssavings",
        password="Password123",
        account_type="SAVINGS",
        initial_deposit=Decimal("150.00"),
    )
    # Savings requires $50.00 minimum balance -> max withdrawable is $100.00
    assert savings.max_withdrawable_amount() == Decimal("100.00")
    with pytest.raises(InsufficientFundsError):
        service.withdraw(savings, Decimal("100.01"))
    service.withdraw(savings, Decimal("100.00"), description="Transfer")
    assert savings.balance == Decimal("50.00")

    checking = service.register_account(
        owner_name="Casey Checking",
        username="cchecking",
        password="Password123",
        account_type="CHECKING",
        initial_deposit=Decimal("50.00"),
    )
    # Checking has $250.00 overdraft -> max withdrawable is $300.00
    assert checking.max_withdrawable_amount() == Decimal("300.00")
    service.withdraw(checking, Decimal("150.00"), description="Rent portion")
    assert checking.balance == Decimal("-100.00")


def test_invalid_amounts_rejected(service: BankingService):
    demo_user, demo_pass = service.demo_credentials
    acc = service.login(demo_user, demo_pass)
    with pytest.raises(InvalidAmountError):
        service.deposit(acc, Decimal("0.00"))
    with pytest.raises(InvalidAmountError):
        service.withdraw(acc, Decimal("-25.00"))


def test_password_hasher_salted_and_verifiable():
    h1 = PasswordHasher.hash_password("MySecurePass!9")
    h2 = PasswordHasher.hash_password("MySecurePass!9")
    assert h1 != h2
    assert PasswordHasher.verify_password("MySecurePass!9", h1)
    assert PasswordHasher.verify_password("MySecurePass!9", h2)
    assert not PasswordHasher.verify_password("OtherPass", h1)
