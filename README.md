# Datheon OOP & System Design Internship

Submitted by: **Your Name** | Batch 01 | Application ID: DT-2026-1NB6R

All four tasks are implemented in **Python 3** using only the standard library (no installs needed).

## Repository Structure

| Folder | Task | Concepts |
|---|---|---|
| `task1_banking_engine/` | Multi-Currency Banking & Ledger Engine | 4 Pillars of OOP |
| `task2_solid_notifications/` | Notification & Alert Dispatch Framework | 5 SOLID principles, Dependency Injection |
| `task3_design_patterns/` | E-Commerce Order Pipeline | Singleton, Factory, Observer |
| `task4_parking_lot/` | Smart Parking Lot (LLD) | Strategy pattern, UML, modular design |

## Task 1: Multi-Currency Banking & Ledger Engine
- **Abstraction:** abstract `Account` (`accrue_interest`, `deduct_fees`) and `Transaction`
- **Encapsulation:** private balance/history, validation, read-only properties
- **Inheritance:** `SavingsAccount`, `CheckingAccount` (overdraft), `HighYieldAccount`
- **Polymorphism:** `Deposit`, `Withdrawal`, `Transfer`, `MonthEnd` all run through `execute()`
- Multi-currency (USD, EUR, GBP, INR) using `Decimal` for exact money math

```
cd task1_banking_engine
python banking_engine.py
```

## Task 2: SOLID Notification & Alert Dispatch Framework
- **S**: channels deliver, loggers log, service orchestrates
- **O**: new channels (e.g. Telegram) plug in without editing `NotificationService`
- **L**: Email, SMS, Slack, WhatsApp are fully interchangeable
- **I**: small interfaces `Sender`, `RecipientValidator`, `Logger`
- **D**: channels and logger are injected into the service

```
cd task2_solid_notifications
python notification_system.py
python -m unittest test_notification_system
```

## Task 3: E-Commerce Order Pipeline (Design Patterns)
- **Singleton:** thread-safe `ConfigManager`
- **Factory:** `PaymentFactory` creates CreditCard, UPI, PayPal, Crypto handlers
- **Observer:** `Order` broadcasts status changes to Logistics, Invoice and Email listeners

```
cd task3_design_patterns
python order_pipeline.py
python -m unittest test_order_pipeline
```

## Task 4: Smart Parking Lot (Low-Level Design)
- Multi-floor lot for Motorcycles, Compact Cars, Large SUVs and EVs
- Automated slot allocation (`NearestSlotStrategy`) and ticket/receipt generation
- Dynamic hourly pricing: vehicle rates, peak surcharge, long-stay discount
- UML class diagram: see [`UML_diagram.md`](task4_parking_lot/UML_diagram.md)

```
cd task4_parking_lot
python parking_lot.py
python -m unittest test_parking_lot
```

## Run All Tests
```
python -m unittest discover -s task2_solid_notifications
python -m unittest discover -s task3_design_patterns
python -m unittest discover -s task4_parking_lot
```
