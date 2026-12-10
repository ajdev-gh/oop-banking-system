"""SQLite database connection and schema initialization."""

from pathlib import Path
import sqlite3


def get_default_db_path() -> Path:
    """Return a writable user data path suitable for both dev runs and frozen executables."""
    base_dir = Path.home() / ".apex_vault_banking"
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / "banking.db"


class DatabaseManager:
    """Manages SQLite connections and creates required tables."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path else get_default_db_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def initialize_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS accounts (
                    account_number TEXT PRIMARY KEY,
                    username TEXT NOT NULL UNIQUE,
                    owner_name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    account_type TEXT NOT NULL CHECK (account_type IN ('SAVINGS', 'CHECKING')),
                    balance TEXT NOT NULL,
                    policy_limit TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    transaction_id TEXT PRIMARY KEY,
                    account_number TEXT NOT NULL,
                    tx_type TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    balance_after TEXT NOT NULL,
                    description TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (account_number) REFERENCES accounts(account_number) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_transactions_account
                    ON transactions(account_number, timestamp DESC);
                """
            )
