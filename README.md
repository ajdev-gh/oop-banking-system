# Apex Vault Banking System

A modular, object-oriented desktop banking application built in Python with:
- **OOP Architecture**: `BankAccount` (abstract base class) with `SavingsAccount` and `CheckingAccount` subclasses, immutable `Transaction` records, and domain exceptions.
- **Embedded SQLite Persistence**: Stores account metadata, PBKDF2-HMAC-SHA256 salted password hashes, and ledger transactions in `~/.apex_vault_banking/banking.db` (configurable via path).
- **Pre-seeded Demo Account + Self-Service Registration**: Sign in immediately with `demo` / `Password123!` or register new `SAVINGS` or `CHECKING` accounts from the Sign-In screen.
- **Desktop GUI (`tkinter`)**: Sign in, register, deposit, withdraw, and inspect transaction history.
- **Reproducible `flake-parts` Dev Shell & Nix Package**: Standardized Python 3.12 + `pytest` + `pyinstaller` + `ruff` environment.
- **Multi-OS GitHub Actions Release Workflow**: Compiles single-file executables for Linux, macOS, and Windows and publishes them to GitHub Releases.

## Demo Credentials
- **Username**: `demo`
- **Password**: `Password123!`

## Running Tests & App Locally
```bash
pytest -v
python -m banking.main
```

## Building Single-File Executable with PyInstaller
```bash
pyinstaller --noconfirm --onefile --windowed --name ApexVaultBanking banking/main.py
```
