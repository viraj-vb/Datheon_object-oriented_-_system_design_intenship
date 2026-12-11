import unittest
from order_pipeline import *


class TestPatterns(unittest.TestCase):
    def test_singleton(self):
        self.assertIs(ConfigManager(), ConfigManager())

    def test_singleton_shared_state(self):
        ConfigManager().set("store_name", "X")
        self.assertEqual(ConfigManager().get("store_name"), "X")
        ConfigManager().set("store_name", "Datheon Store")

    def test_factory_types(self):
        self.assertIsInstance(PaymentFactory.create("UPI"), UPIPayment)
        self.assertIsInstance(PaymentFactory.create("creditcard"), CreditCardPayment)
        self.assertIsInstance(PaymentFactory.create("PayPal"), PayPalPayment)
        self.assertIsInstance(PaymentFactory.create("crypto"), CryptoPayment)

    def test_factory_invalid(self):
        with self.assertRaises(ValueError):
            PaymentFactory.create("cash")

    def test_observer_notified(self):
        o, email = Order("A", {"x": 100.0}), EmailListener()
        o.subscribe(email)
        o.place(); o.pay("upi")
        self.assertEqual(len(email.events), 2)

    def test_unsubscribe(self):
        o, email = Order("A", {"x": 100.0}), EmailListener()
        o.subscribe(email); o.unsubscribe(email)
        o.place()
        self.assertEqual(email.events, [])


if __name__ == "__main__":
    unittest.main()
