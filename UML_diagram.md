# Smart Parking Lot - UML Class Diagram

(Renders automatically on GitHub using Mermaid.)

```mermaid
classDiagram
    class Vehicle {
        <<abstract>>
        +plate: str
        +vehicle_type: VehicleType
    }
    class Motorcycle
    class CompactCar
    class LargeSUV
    class ElectricVehicle
    Vehicle <|-- Motorcycle
    Vehicle <|-- CompactCar
    Vehicle <|-- LargeSUV
    Vehicle <|-- ElectricVehicle

    class VehicleType { <<enum>> MOTORCYCLE COMPACT SUV EV }
    class SlotType { <<enum>> MOTORCYCLE COMPACT LARGE EV_CHARGING }

    class ParkingSlot {
        +floor: int
        +number: int
        +slot_type: SlotType
        +vehicle: Vehicle
        +slot_id()
        +is_free()
        +park(vehicle)
        +release()
    }
    class ParkingFloor {
        +number: int
        +slots: List~ParkingSlot~
        +free_slots(slot_type)
    }

    class SlotAllocationStrategy {
        <<interface>>
        +find_slot(floors, vehicle)
    }
    class NearestSlotStrategy
    SlotAllocationStrategy <|.. NearestSlotStrategy

    class PricingStrategy {
        <<interface>>
        +calculate(vehicle, entry, exit)
    }
    class DynamicHourlyPricing
    PricingStrategy <|.. DynamicHourlyPricing

    class Ticket {
        +ticket_id: str
        +vehicle: Vehicle
        +slot: ParkingSlot
        +entry_time: datetime
    }
    class Receipt {
        +ticket: Ticket
        +exit_time: datetime
        +fee: float
    }

    class ParkingLot {
        +floors: List~ParkingFloor~
        +park(vehicle, entry_time) Ticket
        +unpark(ticket_id, exit_time) Receipt
        +availability()
    }

    ParkingLot "1" o-- "many" ParkingFloor
    ParkingFloor "1" *-- "many" ParkingSlot
    ParkingSlot --> SlotType
    Vehicle --> VehicleType
    ParkingSlot "0..1" --> "1" Vehicle : holds
    ParkingLot --> SlotAllocationStrategy : uses
    ParkingLot --> PricingStrategy : uses
    ParkingLot ..> Ticket : creates
    ParkingLot ..> Receipt : creates
    Ticket --> Vehicle
    Ticket --> ParkingSlot
    Receipt --> Ticket
```
