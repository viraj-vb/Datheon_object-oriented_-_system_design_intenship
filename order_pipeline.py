"""
Task 3: Creational & Behavioral Design Patterns - E-Commerce Order Pipeline

Singleton -> ConfigManager      : one shared configuration object for the whole app
Factory   -> PaymentFactory     : creates the right payment handler (CreditCard, UPI, PayPal, Crypto)
Observer  -> Order + listeners  : order status changes are broadcast to logistics, invoicing, email
"""
import threading
from abc import ABC, abstractmethod
from enum import Enum
from itertools import count


# =============================================================== SINGLETON
class ConfigManager:
    """Thread-safe Singleton: every ConfigManager() call returns the SAME object."""
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:                              # double-checked locking
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst._settings = {
                        "currency": "INR",
                        "tax_rate": 0.18,
                        "store_name": "Datheon Store",
                        "crypto_discount": 0.02,
                    }
                    cls._instance = inst
        return cls._instance

    def get(self, key, default=None):
        return self._settings.get(key, default)

    def set(self, key, value):
        self._settings[key] = value


# ================================================================= FACTORY
class PaymentHandler(ABC):
    @abstractmethod
    def pay(self, amount: float) -> str: ...


class CreditCardPayment(PaymentHandler):
    def pay(self, amount):
        return f"Charged {amount:.2f} to credit card"

class UPIPayment(PaymentHandler):
    def pay(self, amount):
        return f"UPI payment of {amount:.2f} received"

class PayPalPayment(PaymentHandler):
    def pay(self, amount):
        return f"PayPal transfer of {amount:.2f} completed"

class CryptoPayment(PaymentHandler):
    def pay(self, amount):
        discounted = amount * (1 - ConfigManager().get("crypto_discount"))
        return f"Crypto payment of {discounted:.2f} confirmed (discount applied)"


class PaymentFactory:
    """Factory Method: callers ask by name, never use concrete classes directly."""
    _registry = {
        "creditcard": CreditCardPayment,
        "upi": UPIPayment,
        "paypal": PayPalPayment,
        "crypto": CryptoPayment,
    }

    @classmethod
    def create(cls, method: str) -> PaymentHandler:
        handler = cls._registry.get(method.lower())
        if handler is None:
            raise ValueError(f"Unsupported payment method: {method}")
        return handler()

    @classmethod
    def register(cls, name, handler_cls):               # extend without editing code
        cls._registry[name.lower()] = handler_cls


# ================================================================ OBSERVER
class OrderStatus(Enum):
    PLACED = "PLACED"
    PAID = "PAID"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class OrderListener(ABC):
    @abstractmethod
    def update(self, order: "Order", status: OrderStatus) -> None: ...


class LogisticsListener(OrderListener):
    def __init__(self): self.events = []
    def update(self, order, status):
        if status in (OrderStatus.PAID, OrderStatus.SHIPPED, OrderStatus.DELIVERED):
            self.events.append(f"[Logistics] Order #{order.order_id} -> {status.value}")
            print(self.events[-1])

class InvoiceListener(OrderListener):
    def __init__(self): self.events = []
    def update(self, order, status):
        if status == OrderStatus.PAID:
            cfg = ConfigManager()
            tax = order.total * cfg.get("tax_rate")
            self.events.append(f"[Invoice]   Order #{order.order_id}: "
                               f"{order.total:.2f} + tax {tax:.2f} = {order.total + tax:.2f} {cfg.get('currency')}")
            print(self.events[-1])

class EmailListener(OrderListener):
    def __init__(self): self.events = []
    def update(self, order, status):
        self.events.append(f"[Email]     To {order.customer}: your order #{order.order_id} is {status.value}")
        print(self.events[-1])


class Order:
    """Subject: notifies every subscribed listener when its status changes."""
    _ids = count(1001)

    def __init__(self, customer, items):
        self.order_id = next(Order._ids)
        self.customer = customer
        self.items = items                              # {name: price}
        self.status = None
        self._listeners = []

    @property
    def total(self):
        return sum(self.items.values())

    def subscribe(self, listener: OrderListener):
        self._listeners.append(listener)

    def unsubscribe(self, listener: OrderListener):
        self._listeners.remove(listener)

    def _set_status(self, status):
        self.status = status
        for l in self._listeners:
            l.update(self, status)

    def place(self):   self._set_status(OrderStatus.PLACED)

    def pay(self, method: str):
        handler = PaymentFactory.create(method)          # Factory
        print(f"  {handler.pay(self.total)}")
        self._set_status(OrderStatus.PAID)

    def ship(self):    self._set_status(OrderStatus.SHIPPED)
    def deliver(self): self._set_status(OrderStatus.DELIVERED)
    def cancel(self):  self._set_status(OrderStatus.CANCELLED)


# ===================================================================== DEMO
if __name__ == "__main__":
    # Singleton proof
    a, b = ConfigManager(), ConfigManager()
    print("Same config instance:", a is b)

    order = Order("Virajbankar", {"Keyboard": 1500.0, "Mouse": 700.0})
    order.subscribe(LogisticsListener())
    order.subscribe(InvoiceListener())
    order.subscribe(EmailListener())

    print("\n--- Order lifecycle ---")
    order.place()
    order.pay("upi")
    order.ship()
    order.deliver()

    print("\n--- Different payment via Factory ---")
    o2 = Order("Alice", {"Laptop": 50000.0})
    o2.subscribe(EmailListener())
    o2.place()
    o2.pay("crypto")

    print("\n--- Unsupported method ---")
    try:
        o2.pay("cash")
    except ValueError as e:
        print("Error:", e)
