import unittest
from notification_system import *


class BrokenChannel(Sender):
    name = "Broken"
    def send(self, message):
        raise RuntimeError("network down")


class TestNotifications(unittest.TestCase):
    def setUp(self):
        self.log = MemoryLogger()
        self.service = NotificationService(
            [EmailChannel(), SMSChannel(), SlackChannel(), WhatsAppChannel()], self.log)

    def test_email_success(self):
        r = self.service.dispatch(Message("a@b.com", "hi"), ["Email"])[0]
        self.assertTrue(r.success)

    def test_invalid_recipient(self):
        r = self.service.dispatch(Message("bad", "hi"), ["Email"])[0]
        self.assertFalse(r.success)

    def test_every_channel_substitutable(self):      # Liskov
        for ch in (EmailChannel(), SMSChannel(), SlackChannel(), WhatsAppChannel()):
            self.assertIsInstance(ch.send(Message("x", "y")), DeliveryResult)

    def test_open_closed_new_channel(self):
        self.service.register(TelegramChannel())
        r = self.service.dispatch(Message("@devops_team", "hi"), ["Telegram"])[0]
        self.assertTrue(r.success)

    def test_failure_isolated(self):
        self.service.register(BrokenChannel())
        res = self.service.dispatch(Message("a@b.com", "hi"), ["Broken", "Email"])
        self.assertFalse(res[0].success)
        self.assertTrue(res[1].success)

    def test_logger_injected(self):
        self.service.dispatch(Message("a@b.com", "hi"), ["Email"])
        self.assertEqual(len(self.log.entries), 1)


if __name__ == "__main__":
    unittest.main()
