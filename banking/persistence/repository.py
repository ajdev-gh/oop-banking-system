"""SQLite repository for accounts, password hashes, transactions, and demo account seeding."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional, Tuple

from banking.domain.account import BankAccount, CheckingAccount, SavingsAccount
from banking.domain.exceptions import AuthenticationError, DuplicateAccountError
from banking.domain.transaction import Transaction, TransactionType
from banking.persistence.database import DatabaseManager
from banking.services.auth_service import PasswordHasher


class SqliteBankingRepository:
    """Persists accounts and ledger transactions in SQLite and seeds a demo account."""

    DEMO_USERNAME = "demo"
    DEMO_PASSWORD = "Password123!"
    DEMO_OWNER_NAME = "Alex Rivera (Demo)"
    DEMO_ACCOUNT_NUMBER = "ACC-100001"

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager
        self._db.initialize_schema()
        self.ensure_demo_account()

    def ensure_demo_account(self) -> None:
        """Seed a demo account if no demo user exists yet."""
        if self._get_user_row_by_username(self.DEMO_USERNAME) is not None:
            return

        demo_account = SavingsAccount(
            account_number=self.DEMO_ACCOUNT_NUMBER,
            owner_name=self.DEMO_OWNER_NAME,
            username=self.DEMO_USERNAME,
            initial_balance=Decimal("1500.00"),
        )
        demo_account.deposit(Decimal("250.00"), description="Initial paycheck deposit")
        demo_account.withdraw(Decimal("120.00"), description="Grocery purchase")

        password_hash = PasswordHasher.hash_password(self.DEMO_PASSWORD)
        self.create_account(demo_account, password_hash)

    def _get_user_row_by_username(self, username: str):
        clean_user = username.strip().lower()
        with self._db.connect() as conn:
            return conn.execute(
                "SELECT * FROM accounts WHERE username = ?",
                (clean_user,),
            ).fetchone()

    def create_account(self, account: BankAccount, password_hash: str) -> None:
        clean_user = account.username.strip().lower()
        if self._get_user_row_by_username(clean_user) is not None:
            raise DuplicateAccountError(f"Username '{clean_user}' is already registered.")

        policy_limit = (
            account.minimum_balance
            if isinstance(account, SavingsAccount)
            else account.overdraft_limit
            if isinstance(account, CheckingAccount)
            else Decimal("0.00")
        )

        with self._db.connect() as conn:
            conn.execute(
                """
                INSERT INTO accounts (
                    account_number, username, owner_name, password_hash,
                    account_type, balance, policy_limit, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    account.account_number,
                    clean_user,
                    account.owner_name,
                    password_hash,
                    account.account_type,
                    f"{account.balance:.2f}",
                    f"{policy_limit:.2f}",
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            for tx in account.transactions:
                self._insert_transaction(conn, tx)

    def authenticate_and_load(self, username: str, password: str) -> BankAccount:
        row = self._get_user_row_by_username(username)
        if row is None or not PasswordHasher.verify_password(password, row["password_hash"]):
            raise AuthenticationError("Invalid username or password.")
        return self._load_account_from_row(row)

    def save_account_state(self, account: BankAccount, new_transactions: List[Transaction]) -> None:
        policy_limit = (
            account.minimum_balance
            if isinstance(account, SavingsAccount)
            else account.overdraft_limit
            if isinstance(account, CheckingAccount)
            else Decimal("0.00")
        )
        with self._db.connect() as conn:
            conn.execute(
                """
                UPDATE accounts
                SET balance = ?, policy_limit = ?
                WHERE account_number = ?
                """,
                (f"{account.balance:.2f}", f"{policy_limit:.2f}", account.account_number),
            )
            for tx in new_transactions:
                self._insert_transaction(conn, tx)

    def list_transactions(self, account_number: str) -> List[Transaction]:
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT transaction_id, account_number, tx_type, amount, balance_after, description, timestamp
                FROM transactions
                WHERE account_number = ?
                ORDER BY timestamp DESC, rowid DESC
                """,
                (account_number,),
            ).fetchall()

        result: List[Transaction] = []
        for r in rows:
            result.append(
                Transaction(
                    transaction_id=r["transaction_id"],
                    account_number=r["account_number"],
                    tx_type=TransactionType(r["tx_type"]),
                    amount=Decimal(r["amount"]),
                    balance_after=Decimal(r["balance_after"]),
                    description=r["description"],
                    timestamp=datetime.fromisoformat(r["timestamp"]),
                )
            )
        return result

    def generate_next_account_number(self) -> str:
        with self._db.connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM accounts").fetchone()
            count = int(row["cnt"]) if row else 0
        return f"ACC-{100001 + count}"

    def _insert_transaction(self, conn, tx: Transaction) -> None:
        conn.execute(
            """
            INSERT OR IGNORE INTO transactions (
                transaction_id, account_number, tx_type, amount, balance_after, description, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tx.transaction_id,
                tx.account_number,
                tx.tx_type.value,
                f"{tx.amount:.2f}",
                f"{tx.balance_after:.2f}",
                tx.description,
                tx.timestamp.isoformat(),
            ),
        )

    def _load_account_from_row(self, row) -> BankAccount:
        acc_num = row["account_number"]
        txs = self.list_transactions(acc_num)
        txs_chronological = list(reversed(txs))
        balance = Decimal(row["balance"])
        policy_limit = Decimal(row["policy_limit"])
        acc_type = row["account_type"]

        if acc_type == "SAVINGS":
            return SavingsAccount(
                account_number=acc_num,
                owner_name=row["owner_name"],
                username=row["username"],
                initial_balance=balance,
                minimum_balance=policy_limit,
                transactions=txs_chronological,
            )
        if acc_type == "CHECKING":
            return CheckingAccount(
                account_number=acc_num,
                owner_name=row["owner_name"],
                username=row["username"],
                initial_balance=balance,
                overdraft_limit=policy_limit,
                transactions=txs_chronological,
            )
        raise ValueError(f"Unsupported account type in database: {acc_type}")
