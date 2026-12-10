"""Tkinter desktop GUI for the OOP Banking System."""

from decimal import Decimal, InvalidOperation
import tkinter as tk
from tkinter import messagebox, ttk

from banking.domain.account import BankAccount
from banking.domain.exceptions import BankingError
from banking.persistence.database import DatabaseManager
from banking.persistence.repository import SqliteBankingRepository
from banking.services.banking_service import BankingService


class BankingApp:
    """Main desktop application window managing Sign-In / Registration and Account Dashboard."""

    def __init__(self, root: tk.Tk, service: BankingService) -> None:
        self.root = root
        self.service = service
        self.current_account: BankAccount | None = None

        self.root.title("Apex Vault Banking — Desktop OOP Banking System")
        self.root.geometry("920x620")
        self.root.minsize(820, 560)

        self._configure_styles()
        self.container = ttk.Frame(self.root, padding=16)
        self.container.pack(fill=tk.BOTH, expand=True)

        self.show_auth_screen()

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        available_themes = style.theme_names()
        for candidate in ("clam", "vista", "aqua"):
            if candidate in available_themes:
                style.theme_use(candidate)
                break

        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10))
        style.configure("CardTitle.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("Balance.TLabel", font=("Segoe UI", 22, "bold"))
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=6)

    def _clear_container(self) -> None:
        for child in self.container.winfo_children():
            child.destroy()

    def show_auth_screen(self) -> None:
        self.current_account = None
        self._clear_container()

        header = ttk.Frame(self.container)
        header.pack(fill=tk.X, pady=(0, 14))
        ttk.Label(header, text="Apex Vault Banking", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(
            header,
            text="Sign in to access your account or register a new Savings / Checking account below.",
            style="Subtitle.TLabel",
        ).pack(anchor=tk.W)

        demo_user, demo_pass = self.service.demo_credentials
        demo_banner = ttk.Labelframe(self.container, text="Demo Account Credentials (Pre-seeded in SQLite)", padding=10)
        demo_banner.pack(fill=tk.X, pady=(0, 14))
        ttk.Label(
            demo_banner,
            text=f"Username: {demo_user}    |    Password: {demo_pass}    |    Account Type: SAVINGS",
        ).pack(side=tk.LEFT)
        ttk.Button(
            demo_banner,
            text="Fill & Sign In Demo",
            command=lambda: self._quick_demo_login(demo_user, demo_pass),
        ).pack(side=tk.RIGHT)

        notebook = ttk.Notebook(self.container)
        notebook.pack(fill=tk.BOTH, expand=True)

        sign_in_tab = ttk.Frame(notebook, padding=20)
        register_tab = ttk.Frame(notebook, padding=20)
        notebook.add(sign_in_tab, text="  Sign In  ")
        notebook.add(register_tab, text="  Register New Account  ")

        self._build_sign_in_tab(sign_in_tab)
        self._build_register_tab(register_tab)

    def _quick_demo_login(self, username: str, password: str) -> None:
        try:
            account = self.service.login(username, password)
            self.current_account = account
            self.show_dashboard_screen()
        except BankingError as exc:
            messagebox.showerror("Sign-In Failed", str(exc))

    def _build_sign_in_tab(self, parent: ttk.Frame) -> None:
        form = ttk.Frame(parent)
        form.pack(anchor=tk.NW, pady=10)

        ttk.Label(form, text="Username", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky=tk.W, pady=6)
        self.login_user_var = tk.StringVar(value=self.service.demo_credentials[0])
        ttk.Entry(form, textvariable=self.login_user_var, width=32).grid(row=0, column=1, padx=10, pady=6)

        ttk.Label(form, text="Password", font=("Segoe UI", 10, "bold")).grid(row=1, column=0, sticky=tk.W, pady=6)
        self.login_pass_var = tk.StringVar(value=self.service.demo_credentials[1])
        ttk.Entry(form, textvariable=self.login_pass_var, show="*", width=32).grid(row=1, column=1, padx=10, pady=6)

        ttk.Button(
            form,
            text="Sign In",
            style="Accent.TButton",
            command=self._handle_login,
        ).grid(row=2, column=1, sticky=tk.W, padx=10, pady=14)

    def _handle_login(self) -> None:
        username = self.login_user_var.get().strip()
        password = self.login_pass_var.get()
        if not username or not password:
            messagebox.showwarning("Missing Fields", "Please enter both username and password.")
            return
        try:
            self.current_account = self.service.login(username, password)
            self.show_dashboard_screen()
        except BankingError as exc:
            messagebox.showerror("Authentication Error", str(exc))

    def _build_register_tab(self, parent: ttk.Frame) -> None:
        form = ttk.Frame(parent)
        form.pack(anchor=tk.NW, pady=10)

        ttk.Label(form, text="Full Name", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky=tk.W, pady=6)
        self.reg_name_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.reg_name_var, width=34).grid(row=0, column=1, padx=10, pady=6)

        ttk.Label(form, text="Username", font=("Segoe UI", 10, "bold")).grid(row=1, column=0, sticky=tk.W, pady=6)
        self.reg_user_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.reg_user_var, width=34).grid(row=1, column=1, padx=10, pady=6)

        ttk.Label(form, text="Password (min 4 chars)", font=("Segoe UI", 10, "bold")).grid(
            row=2, column=0, sticky=tk.W, pady=6
        )
        self.reg_pass_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.reg_pass_var, show="*", width=34).grid(row=2, column=1, padx=10, pady=6)

        ttk.Label(form, text="Account Type", font=("Segoe UI", 10, "bold")).grid(row=3, column=0, sticky=tk.W, pady=6)
        self.reg_type_var = tk.StringVar(value="SAVINGS")
        type_combo = ttk.Combobox(
            form,
            textvariable=self.reg_type_var,
            values=["SAVINGS", "CHECKING"],
            state="readonly",
            width=31,
        )
        type_combo.grid(row=3, column=1, padx=10, pady=6)

        ttk.Label(form, text="Initial Deposit ($)", font=("Segoe UI", 10, "bold")).grid(
            row=4, column=0, sticky=tk.W, pady=6
        )
        self.reg_deposit_var = tk.StringVar(value="250.00")
        ttk.Entry(form, textvariable=self.reg_deposit_var, width=34).grid(row=4, column=1, padx=10, pady=6)

        ttk.Button(
            form,
            text="Create Account & Sign In",
            style="Accent.TButton",
            command=self._handle_register,
        ).grid(row=5, column=1, sticky=tk.W, padx=10, pady=14)

    def _handle_register(self) -> None:
        owner_name = self.reg_name_var.get().strip()
        username = self.reg_user_var.get().strip()
        password = self.reg_pass_var.get()
        acc_type = self.reg_type_var.get().strip()
        raw_deposit = self.reg_deposit_var.get().strip()

        if not owner_name or not username or not password:
            messagebox.showwarning("Missing Fields", "Full name, username, and password are required.")
            return

        try:
            deposit_val = Decimal(raw_deposit)
            self.current_account = self.service.register_account(
                owner_name=owner_name,
                username=username,
                password=password,
                account_type=acc_type,
                initial_deposit=deposit_val,
            )
            messagebox.showinfo(
                "Account Created",
                f"Welcome, {self.current_account.owner_name}! Account {self.current_account.account_number} is active.",
            )
            self.show_dashboard_screen()
        except (InvalidOperation, ValueError, BankingError) as exc:
            messagebox.showerror("Registration Failed", str(exc))

    def show_dashboard_screen(self) -> None:
        assert self.current_account is not None
        self._clear_container()

        top_bar = ttk.Frame(self.container)
        top_bar.pack(fill=tk.X, pady=(0, 12))
        ttk.Label(
            top_bar,
            text=f"{self.current_account.owner_name}  ({self.current_account.account_number})",
            style="Title.TLabel",
        ).pack(side=tk.LEFT)
        ttk.Button(top_bar, text="Sign Out", command=self.show_auth_screen).pack(side=tk.RIGHT)

        summary_card = ttk.Labelframe(self.container, text="Account Summary", padding=14)
        summary_card.pack(fill=tk.X, pady=(0, 12))

        self.balance_label = ttk.Label(
            summary_card,
            text=f"${self.current_account.balance:,.2f}",
            style="Balance.TLabel",
        )
        self.balance_label.pack(side=tk.LEFT)

        info_box = ttk.Frame(summary_card)
        info_box.pack(side=tk.RIGHT, anchor=tk.E)
        ttk.Label(info_box, text=f"Account Type: {self.current_account.account_type}").pack(anchor=tk.E)
        self.limit_label = ttk.Label(
            info_box,
            text=f"Max Withdrawable Now: ${self.current_account.max_withdrawable_amount():,.2f}",
        )
        self.limit_label.pack(anchor=tk.E)

        actions_frame = ttk.Frame(self.container)
        actions_frame.pack(fill=tk.X, pady=(0, 12))

        deposit_box = ttk.Labelframe(actions_frame, text="Deposit Funds", padding=12)
        deposit_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))
        ttk.Label(deposit_box, text="Amount ($):").grid(row=0, column=0, sticky=tk.W, pady=4)
        self.deposit_amount_var = tk.StringVar()
        ttk.Entry(deposit_box, textvariable=self.deposit_amount_var, width=18).grid(row=0, column=1, pady=4, padx=6)
        ttk.Label(deposit_box, text="Note:").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.deposit_desc_var = tk.StringVar(value="Deposit")
        ttk.Entry(deposit_box, textvariable=self.deposit_desc_var, width=18).grid(row=1, column=1, pady=4, padx=6)
        ttk.Button(deposit_box, text="Deposit", command=self._handle_deposit).grid(
            row=2, column=1, sticky=tk.E, pady=(8, 0), padx=6
        )

        withdraw_box = ttk.Labelframe(actions_frame, text="Withdraw Funds", padding=12)
        withdraw_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8, 0))
        ttk.Label(withdraw_box, text="Amount ($):").grid(row=0, column=0, sticky=tk.W, pady=4)
        self.withdraw_amount_var = tk.StringVar()
        ttk.Entry(withdraw_box, textvariable=self.withdraw_amount_var, width=18).grid(row=0, column=1, pady=4, padx=6)
        ttk.Label(withdraw_box, text="Note:").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.withdraw_desc_var = tk.StringVar(value="Withdrawal")
        ttk.Entry(withdraw_box, textvariable=self.withdraw_desc_var, width=18).grid(row=1, column=1, pady=4, padx=6)
        ttk.Button(withdraw_box, text="Withdraw", command=self._handle_withdraw).grid(
            row=2, column=1, sticky=tk.E, pady=(8, 0), padx=6
        )

        history_box = ttk.Labelframe(self.container, text="Transaction History", padding=10)
        history_box.pack(fill=tk.BOTH, expand=True)

        columns = ("timestamp", "tx_id", "type", "amount", "balance_after", "description")
        self.tree = ttk.Treeview(history_box, columns=columns, show="headings", height=8)
        headings = {
            "timestamp": ("Timestamp (UTC)", 170),
            "tx_id": ("Transaction ID", 125),
            "type": ("Type", 130),
            "amount": ("Amount ($)", 110),
            "balance_after": ("Balance After ($)", 130),
            "description": ("Description", 200),
        }
        for col, (title, width) in headings.items():
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor=tk.W if col in ("timestamp", "tx_id", "description") else tk.E)

        scrollbar = ttk.Scrollbar(history_box, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self._refresh_dashboard()

    def _handle_deposit(self) -> None:
        assert self.current_account is not None
        raw_amount = self.deposit_amount_var.get().strip()
        desc = self.deposit_desc_var.get().strip() or "Deposit"
        try:
            amount = Decimal(raw_amount)
            self.service.deposit(self.current_account, amount, description=desc)
            self.deposit_amount_var.set("")
            self._refresh_dashboard()
            messagebox.showinfo("Deposit Successful", f"Deposited ${amount:.2f}.")
        except (InvalidOperation, BankingError) as exc:
            messagebox.showerror("Deposit Failed", str(exc))

    def _handle_withdraw(self) -> None:
        assert self.current_account is not None
        raw_amount = self.withdraw_amount_var.get().strip()
        desc = self.withdraw_desc_var.get().strip() or "Withdrawal"
        try:
            amount = Decimal(raw_amount)
            self.service.withdraw(self.current_account, amount, description=desc)
            self.withdraw_amount_var.set("")
            self._refresh_dashboard()
            messagebox.showinfo("Withdrawal Successful", f"Withdrew ${amount:.2f}.")
        except (InvalidOperation, BankingError) as exc:
            messagebox.showerror("Withdrawal Failed", str(exc))

    def _refresh_dashboard(self) -> None:
        assert self.current_account is not None
        self.balance_label.config(text=f"${self.current_account.balance:,.2f}")
        self.limit_label.config(text=f"Max Withdrawable Now: ${self.current_account.max_withdrawable_amount():,.2f}")

        for item in self.tree.get_children():
            self.tree.delete(item)

        for tx in self.service.get_transaction_history(self.current_account):
            ts_str = tx.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            self.tree.insert(
                "",
                tk.END,
                values=(
                    ts_str,
                    tx.transaction_id,
                    tx.tx_type.value,
                    f"{tx.amount:,.2f}",
                    f"{tx.balance_after:,.2f}",
                    tx.description,
                ),
            )


def launch_app(db_path: str | None = None) -> None:
    db_manager = DatabaseManager(db_path=db_path)
    repository = SqliteBankingRepository(db_manager)
    service = BankingService(repository)

    root = tk.Tk()
    BankingApp(root, service)
    root.mainloop()
