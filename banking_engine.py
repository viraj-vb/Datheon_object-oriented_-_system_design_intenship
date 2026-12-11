"""
Task 1: The 4 Pillars of OOP - Multi-Currency Banking & Ledger Engine

Encapsulation  -> private attributes (__balance, __owner...) + validation
Inheritance    -> SavingsAccount / CheckingAccount / HighYieldAccount extend Account
Polymorphism   -> every account/transaction is handled via the same interface
Abstraction    -> abstract Account & Transaction classes with abstract methods
"""
from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP


# ---------------------------------------------------------------- Exceptions
class BankError(Exception):
    """Base class for all banking errors."""

class InsufficientFundsError(BankError):
    pass

class InvalidAmountError(BankError):
    pass


# ------------------------------------------------------------ Currency logic
class CurrencyConverter:
    """Converts amounts using USD as the base currency."""
    _RATES = {"USD": Decimal("1"), "EUR": Decimal("0.92"),
              "GBP": Decimal("0.79"), "INR": Decimal("83.00")}

    @classmethod
    def convert(cls, amount, src, dst):
        if src not in cls._RATES or dst not in cls._RATES:
            raise BankError(f"Unsupported currency: {src}->{dst}")
        usd = Decimal(amount) / cls._RATES[src]
        return (usd * cls._RATES[dst]).quantize(Decimal("0.01"), ROUND_HALF_UP)


def money(x):
    return Decimal(str(x)).quantize(Decimal("0.01"), ROUND_HALF_UP)


# ------------------------------------------------- Abstraction + Encapsulation
class Account(ABC):
    _counter = 1000

    def __init__(self, owner, currency="USD", opening_balance=0):
        if not owner or not owner.strip():
            raise BankError("Owner name is required")
        Account._counter += 1
        self.__account_id = f"ACC{Account._counter}"   # private
        self.__owner = owner.strip()                   # private
        self.__currency = currency                     # private
        self.__balance = Decimal("0.00")               # private
        self.__history = []                            # private ledger
        if opening_balance:
            self.deposit(opening_balance)

    # ---- read-only access (properties)
    @property
    def account_id(self): return self.__account_id
    @property
    def owner(self): return self.__owner
    @property
    def currency(self): return self.__currency
    @property
    def balance(self): return self.__balance
    @property
    def history(self): return tuple(self.__history)   # immutable copy

    # ---- validated state changes
    @staticmethod
    def _validate(amount):
        amount = money(amount)
        if amount <= 0:
            raise InvalidAmountError("Amount must be positive")
        return amount

    def deposit(self, amount, currency=None):
        amount = self._validate(amount)
        if currency and currency != self.__currency:
            amount = CurrencyConverter.convert(amount, currency, self.__currency)
        self.__balance += amount
        self.__log("DEPOSIT", amount)
        return amount

    def withdraw(self, amount, currency=None):
        amount = self._validate(amount)
        if currency and currency != self.__currency:
            amount = CurrencyConverter.convert(amount, currency, self.__currency)
        if self.__balance - amount < -self._overdraft_limit():
            raise InsufficientFundsError(
                f"{self.__account_id}: insufficient funds for {amount} {self.__currency}")
        self.__balance -= amount
        self.__log("WITHDRAW", amount)
        return amount

    def _adjust(self, amount, label):
        """Protected hook for subclasses (interest / fees)."""
        self.__balance += amount
        self.__log(label, abs(amount))

    def __log(self, kind, amount):
        self.__history.append(
            (datetime.now().strftime("%H:%M:%S"), kind, amount, self.__balance))

    # ---- abstract methods every account type MUST implement
    @abstractmethod
    def accrue_interest(self): ...

    @abstractmethod
    def deduct_fees(self): ...

    def _overdraft_limit(self):
        return Decimal("0")

    def __str__(self):
        return (f"[{type(self).__name__}] {self.__account_id} | {self.__owner} | "
                f"{self.__balance} {self.__currency}")


# ------------------------------------------------------------- Inheritance
class SavingsAccount(Account):
    RATE = Decimal("0.02")          # 2% per period
    def accrue_interest(self):
        interest = money(self.balance * self.RATE)
        self._adjust(interest, "INTEREST")
        return interest
    def deduct_fees(self):
        return Decimal("0.00")      # no fees


class CheckingAccount(Account):
    MONTHLY_FEE = Decimal("5.00")
    OVERDRAFT = Decimal("200.00")
    def accrue_interest(self):
        return Decimal("0.00")      # no interest
    def deduct_fees(self):
        self._adjust(-self.MONTHLY_FEE, "FEE")
        return self.MONTHLY_FEE
    def _overdraft_limit(self):
        return self.OVERDRAFT


class HighYieldAccount(Account):
    RATE = Decimal("0.045")
    MIN_BALANCE = Decimal("1000.00")
    PENALTY = Decimal("15.00")
    def accrue_interest(self):
        interest = money(self.balance * self.RATE)
        self._adjust(interest, "INTEREST")
        return interest
    def deduct_fees(self):
        if self.balance < self.MIN_BALANCE:
            self._adjust(-self.PENALTY, "FEE")
            return self.PENALTY
        return Decimal("0.00")


# --------------------------------------- Polymorphic transaction dispatching
class Transaction(ABC):
    @abstractmethod
    def execute(self): ...

class Deposit(Transaction):
    def __init__(self, account, amount, currency=None):
        self.account, self.amount, self.currency = account, amount, currency
    def execute(self):
        self.account.deposit(self.amount, self.currency)
        return f"Deposited {self.amount} to {self.account.account_id}"

class Withdrawal(Transaction):
    def __init__(self, account, amount, currency=None):
        self.account, self.amount, self.currency = account, amount, currency
    def execute(self):
        self.account.withdraw(self.amount, self.currency)
        return f"Withdrew {self.amount} from {self.account.account_id}"

class Transfer(Transaction):
    def __init__(self, source, target, amount):
        self.source, self.target, self.amount = source, target, amount
    def execute(self):
        paid = self.source.withdraw(self.amount)                 # source currency
        self.target.deposit(paid, self.source.currency)          # auto-converted
        return (f"Transferred {paid} {self.source.currency} "
                f"{self.source.account_id} -> {self.target.account_id}")

class MonthEnd(Transaction):
    """Calls the SAME methods on different account types -> polymorphism."""
    def __init__(self, account):
        self.account = account
    def execute(self):
        i, f = self.account.accrue_interest(), self.account.deduct_fees()
        return f"Month-end {self.account.account_id}: interest +{i}, fees -{f}"


class Ledger:
    def __init__(self):
        self.__accounts = {}
        self.__log = []

    def open_account(self, account):
        self.__accounts[account.account_id] = account
        return account

    def process(self, txn: Transaction):
        try:
            msg = txn.execute()                 # polymorphic dispatch
            self.__log.append(("OK", msg))
        except BankError as e:
            msg = f"FAILED: {e}"
            self.__log.append(("ERR", msg))
        print(msg)

    def report(self):
        print("\n=== ACCOUNT SUMMARY ===")
        for acc in self.__accounts.values():
            print(acc)


# ------------------------------------------------------------------- Demo
if __name__ == "__main__":
    bank = Ledger()
    sav = bank.open_account(SavingsAccount("Alice", "USD", 5000))
    chk = bank.open_account(CheckingAccount("Bob", "EUR", 300))
    hy = bank.open_account(HighYieldAccount("Carol", "INR", 50000))

    bank.process(Deposit(sav, 250))
    bank.process(Deposit(chk, 100, "USD"))            # USD -> EUR conversion
    bank.process(Withdrawal(chk, 550))                # uses overdraft
    bank.process(Withdrawal(chk, 500))                # exceeds overdraft -> fails
    bank.process(Transfer(sav, hy, 1000))             # USD -> INR
    bank.process(Deposit(sav, -50))                   # validation error

    for acct in (sav, chk, hy):                       # same call, different behavior
        bank.process(MonthEnd(acct))

    bank.report()

    print("\nEncapsulation check:")
    try:
        sav.balance = 1_000_000                       # blocked: read-only property
    except AttributeError:
        print("Cannot set balance directly")
