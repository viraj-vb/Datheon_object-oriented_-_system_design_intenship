"""
Task 2: SOLID Principles - Notification & Alert Dispatch Framework

S - Single Responsibility : each class has ONE job (channel = deliver, logger = log,
                            validator = validate, service = orchestrate)
O - Open/Closed           : add a new channel by writing a new class; the
                            NotificationService is never modified
L - Liskov Substitution   : any Channel can replace another; all honour the same
                            contract (return DeliveryResult, never crash the caller)
I - Interface Segregation : small interfaces (Sender, RecipientValidator, Logger)
                            instead of one big "do everything" interface
D - Dependency Inversion  : NotificationService depends on abstractions and gets
                            channels + logger injected (Dependency Injection)
"""
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


# ------------------------------------------------------------ Data objects
class Priority(Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3


@dataclass(frozen=True)
class Message:
    recipient: str
    body: str
    subject: str = ""
    priority: Priority = Priority.NORMAL


@dataclass(frozen=True)
class DeliveryResult:
    channel: str
    success: bool
    detail: str


# ------------------------------------------- Abstractions (Interface Segregation)
class Sender(ABC):
    """Anything that can deliver a message."""
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def send(self, message: Message) -> DeliveryResult: ...


class RecipientValidator(ABC):
    """Anything that can validate a recipient address."""
    @abstractmethod
    def is_valid(self, recipient: str) -> bool: ...


class Logger(ABC):
    @abstractmethod
    def log(self, text: str) -> None: ...


# -------------------------------------------------------- Logger implementations
class ConsoleLogger(Logger):
    def log(self, text):
        print(f"  [LOG] {text}")


class MemoryLogger(Logger):
    def __init__(self):
        self.entries = []
    def log(self, text):
        self.entries.append(text)


# ------------------------------------------------------- Channel implementations
class BaseChannel(Sender, RecipientValidator):
    """Shared template: validate -> deliver. Subclasses only add specifics (LSP)."""
    PATTERN = r".+"

    def is_valid(self, recipient):
        return re.fullmatch(self.PATTERN, recipient) is not None

    def send(self, message):
        if not self.is_valid(message.recipient):
            return DeliveryResult(self.name, False, f"Invalid recipient '{message.recipient}'")
        return DeliveryResult(self.name, True, self._deliver(message))

    @abstractmethod
    def _deliver(self, message: Message) -> str: ...


class EmailChannel(BaseChannel):
    PATTERN = r"[\w.+-]+@[\w-]+\.[\w.]+"
    name = "Email"
    def _deliver(self, m):
        return f"Email to {m.recipient} | Subject: {m.subject or '(none)'}"


class SMSChannel(BaseChannel):
    PATTERN = r"\+?\d{10,13}"
    name = "SMS"
    def _deliver(self, m):
        return f"SMS to {m.recipient} | {m.body[:160]}"      # SMS length limit


class SlackChannel(BaseChannel):
    PATTERN = r"[@#][\w-]+"
    name = "Slack"
    def _deliver(self, m):
        return f"Slack message to {m.recipient} | {m.body}"


class WhatsAppChannel(BaseChannel):
    PATTERN = r"\+\d{10,13}"
    name = "WhatsApp"
    def _deliver(self, m):
        return f"WhatsApp to {m.recipient} | {m.body}"


# ----------------------------------------------------- Service (Open/Closed + DIP)
class NotificationService:
    """Orchestrates dispatching. Knows ONLY the abstractions Sender and Logger."""

    def __init__(self, channels: list, logger: Logger):
        self._channels = {c.name: c for c in channels}      # injected
        self._logger = logger                               # injected

    def register(self, channel: Sender):
        """Plug in a new channel at runtime without changing this class."""
        self._channels[channel.name] = channel

    def dispatch(self, message: Message, channel_names=None, recipients=None):
        """Send through chosen channels (default: all). `recipients` can map
        channel name -> its own address."""
        names = channel_names or list(self._channels)
        results = []
        for name in names:
            channel = self._channels.get(name)
            if channel is None:
                result = DeliveryResult(name, False, "Channel not registered")
            else:
                msg = message
                if recipients and name in recipients:
                    msg = Message(recipients[name], message.body,
                                  message.subject, message.priority)
                try:
                    result = channel.send(msg)
                except Exception as exc:                    # one failure never stops others
                    result = DeliveryResult(name, False, f"Error: {exc}")
            self._logger.log(f"{'OK ' if result.success else 'FAIL'} {result.channel}: {result.detail}")
            results.append(result)
        return results


# -------------------------------------------------------------------- Demo
class TelegramChannel(BaseChannel):
    """NEW channel added WITHOUT touching NotificationService (Open/Closed)."""
    PATTERN = r"@\w{5,}"
    name = "Telegram"
    def _deliver(self, m):
        return f"Telegram to {m.recipient} | {m.body}"


if __name__ == "__main__":
    service = NotificationService(
        channels=[EmailChannel(), SMSChannel(), SlackChannel(), WhatsAppChannel()],
        logger=ConsoleLogger(),
    )
    alert = Message("n/a", "Server CPU usage above 90%!", "CRITICAL ALERT", Priority.HIGH)
    targets = {"Email": "admin@company.com", "SMS": "919876543210",
               "Slack": "#ops-alerts", "WhatsApp": "+919876543210"}

    print("1) Send to all channels")
    service.dispatch(alert, recipients=targets)

    print("\n2) Invalid recipient handled gracefully")
    service.dispatch(alert, ["Email"], {"Email": "not-an-email"})

    print("\n3) Add Telegram at runtime (no change to service)")
    service.register(TelegramChannel())
    service.dispatch(alert, ["Telegram"], {"Telegram": "@devops_team"})

    print("\n4) Unknown channel")
    service.dispatch(alert, ["Pigeon"])
