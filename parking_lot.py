"""
Task 4: Low-Level Design - Smart Parking Lot

Features : multi-floor lot, Motorcycles / Compact cars / Large SUVs / Electric Vehicles,
           automated slot allocation, ticket generation, dynamic hourly pricing.
Design   : Strategy pattern for allocation and pricing (easy to swap / extend),
           small single-purpose classes, custom exceptions.
"""
import math
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum


# ================================================================ Exceptions
class ParkingError(Exception): ...
class ParkingFullError(ParkingError): ...
class InvalidTicketError(ParkingError): ...
class DuplicateVehicleError(ParkingError): ...


# ================================================================== Vehicles
class VehicleType(Enum):
    MOTORCYCLE = "Motorcycle"
    COMPACT = "Compact Car"
    SUV = "Large SUV"
    EV = "Electric Vehicle"


class Vehicle(ABC):
    vehicle_type: VehicleType

    def __init__(self, plate: str):
        if not plate or not plate.strip():
            raise ValueError("Plate number is required")
        self.plate = plate.strip().upper()

    def __repr__(self):
        return f"{self.vehicle_type.value}({self.plate})"

class Motorcycle(Vehicle):  vehicle_type = VehicleType.MOTORCYCLE
class CompactCar(Vehicle):  vehicle_type = VehicleType.COMPACT
class LargeSUV(Vehicle):    vehicle_type = VehicleType.SUV
class ElectricVehicle(Vehicle): vehicle_type = VehicleType.EV


# ==================================================================== Slots
class SlotType(Enum):
    MOTORCYCLE = "M"
    COMPACT = "C"
    LARGE = "L"
    EV_CHARGING = "E"


# which slot types each vehicle may use, in order of preference
COMPATIBLE_SLOTS = {
    VehicleType.MOTORCYCLE: [SlotType.MOTORCYCLE, SlotType.COMPACT, SlotType.LARGE],
    VehicleType.COMPACT:    [SlotType.COMPACT, SlotType.LARGE],
    VehicleType.SUV:        [SlotType.LARGE],
    VehicleType.EV:         [SlotType.EV_CHARGING, SlotType.COMPACT, SlotType.LARGE],
}


class ParkingSlot:
    def __init__(self, floor: int, number: int, slot_type: SlotType):
        self.floor, self.number, self.slot_type = floor, number, slot_type
        self.vehicle = None

    @property
    def slot_id(self):
        return f"F{self.floor}-{self.slot_type.value}{self.number:02d}"

    @property
    def is_free(self):
        return self.vehicle is None

    def park(self, vehicle):
        if not self.is_free:
            raise ParkingError(f"Slot {self.slot_id} already occupied")
        self.vehicle = vehicle

    def release(self):
        self.vehicle = None


class ParkingFloor:
    def __init__(self, number: int, layout: dict):
        """layout example: {SlotType.COMPACT: 5, SlotType.LARGE: 2}"""
        self.number = number
        self.slots = []
        n = 1
        for slot_type, qty in layout.items():
            for _ in range(qty):
                self.slots.append(ParkingSlot(number, n, slot_type))
                n += 1

    def free_slots(self, slot_type):
        return [s for s in self.slots if s.slot_type == slot_type and s.is_free]


# ============================================================ Allocation strategy
class SlotAllocationStrategy(ABC):
    @abstractmethod
    def find_slot(self, floors, vehicle): ...


class NearestSlotStrategy(SlotAllocationStrategy):
    """Lowest floor first, best-fitting (smallest suitable) slot type first."""
    def find_slot(self, floors, vehicle):
        for slot_type in COMPATIBLE_SLOTS[vehicle.vehicle_type]:
            for floor in sorted(floors, key=lambda f: f.number):
                free = floor.free_slots(slot_type)
                if free:
                    return free[0]
        return None


# =============================================================== Pricing strategy
class PricingStrategy(ABC):
    @abstractmethod
    def calculate(self, vehicle, entry: datetime, exit_: datetime) -> float: ...


class DynamicHourlyPricing(PricingStrategy):
    """
    - Rate per hour depends on vehicle type
    - Partial hours round UP, minimum 1 hour
    - Peak surcharge (x1.5) for each hour that falls in 17:00-21:00
    - Long-stay discount: hours beyond the 5th are 20% cheaper
    """
    RATES = {VehicleType.MOTORCYCLE: 10.0, VehicleType.COMPACT: 20.0,
             VehicleType.SUV: 30.0, VehicleType.EV: 25.0}
    PEAK = range(17, 21)
    PEAK_MULTIPLIER = 1.5
    DISCOUNT_AFTER_HOURS = 5
    DISCOUNT = 0.20

    def calculate(self, vehicle, entry, exit_):
        if exit_ < entry:
            raise ValueError("Exit time cannot be before entry time")
        hours = max(1, math.ceil((exit_ - entry).total_seconds() / 3600))
        base = self.RATES[vehicle.vehicle_type]
        total = 0.0
        for h in range(hours):
            hour_start = entry + timedelta(hours=h)
            rate = base
            if hour_start.hour in self.PEAK:
                rate *= self.PEAK_MULTIPLIER
            if h >= self.DISCOUNT_AFTER_HOURS:
                rate *= (1 - self.DISCOUNT)
            total += rate
        return round(total, 2)


# =================================================================== Ticketing
@dataclass
class Ticket:
    vehicle: Vehicle
    slot: ParkingSlot
    entry_time: datetime
    ticket_id: str = field(default_factory=lambda: uuid.uuid4().hex[:8].upper())

    def __str__(self):
        return (f"Ticket {self.ticket_id} | {self.vehicle} | Slot {self.slot.slot_id} | "
                f"In: {self.entry_time:%Y-%m-%d %H:%M}")


@dataclass
class Receipt:
    ticket: Ticket
    exit_time: datetime
    fee: float

    def __str__(self):
        return (f"Receipt {self.ticket.ticket_id} | {self.ticket.vehicle.plate} | "
                f"Out: {self.exit_time:%Y-%m-%d %H:%M} | Fee: Rs {self.fee:.2f}")


# ================================================================== Parking lot
class ParkingLot:
    def __init__(self, floors, allocation: SlotAllocationStrategy = None,
                 pricing: PricingStrategy = None):
        self.floors = floors
        self._allocation = allocation or NearestSlotStrategy()   # injected
        self._pricing = pricing or DynamicHourlyPricing()        # injected
        self._active = {}                 # ticket_id -> Ticket
        self._plates = set()

    def park(self, vehicle: Vehicle, entry_time: datetime = None) -> Ticket:
        if vehicle.plate in self._plates:
            raise DuplicateVehicleError(f"{vehicle.plate} is already parked")
        slot = self._allocation.find_slot(self.floors, vehicle)
        if slot is None:
            raise ParkingFullError(f"No free slot for {vehicle.vehicle_type.value}")
        slot.park(vehicle)
        ticket = Ticket(vehicle, slot, entry_time or datetime.now())
        self._active[ticket.ticket_id] = ticket
        self._plates.add(vehicle.plate)
        return ticket

    def unpark(self, ticket_id: str, exit_time: datetime = None) -> Receipt:
        ticket = self._active.get(ticket_id)
        if ticket is None:
            raise InvalidTicketError(f"Ticket {ticket_id} not found or already used")
        exit_time = exit_time or datetime.now()
        fee = self._pricing.calculate(ticket.vehicle, ticket.entry_time, exit_time)
        ticket.slot.release()
        del self._active[ticket_id]
        self._plates.discard(ticket.vehicle.plate)
        return Receipt(ticket, exit_time, fee)

    def availability(self):
        report = {}
        for f in self.floors:
            for st in SlotType:
                report[st] = report.get(st, 0) + len(f.free_slots(st))
        return report


def build_default_lot():
    layout = {SlotType.MOTORCYCLE: 2, SlotType.COMPACT: 3,
              SlotType.LARGE: 2, SlotType.EV_CHARGING: 1}
    return ParkingLot([ParkingFloor(1, layout), ParkingFloor(2, layout)])


# ====================================================================== Demo
if __name__ == "__main__":
    lot = build_default_lot()
    t0 = datetime(2026, 12, 14, 9, 0)

    print("Availability:", {k.name: v for k, v in lot.availability().items()}, "\n")
    tickets = [
        lot.park(Motorcycle("MH12-1111"), t0),
        lot.park(CompactCar("MH12-2222"), t0),
        lot.park(LargeSUV("MH12-3333"), t0),
        lot.park(ElectricVehicle("MH12-4444"), t0),
    ]
    for t in tickets:
        print(t)

    print("\nAvailability:", {k.name: v for k, v in lot.availability().items()}, "\n")
    print(lot.unpark(tickets[0].ticket_id, t0 + timedelta(minutes=40)))     # 1h minimum
    print(lot.unpark(tickets[1].ticket_id, t0 + timedelta(hours=3, minutes=10)))
    print(lot.unpark(tickets[2].ticket_id, datetime(2026, 12, 14, 18, 0)))   # 9h incl. peak
    print(lot.unpark(tickets[3].ticket_id, t0 + timedelta(hours=8)))         # long-stay discount

    print("\nErrors:")
    try:
        lot.unpark("BADTICKET")
    except InvalidTicketError as e:
        print(" ", e)
