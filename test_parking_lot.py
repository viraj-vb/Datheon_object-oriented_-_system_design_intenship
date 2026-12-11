import unittest
from datetime import datetime, timedelta
from parking_lot import *

T0 = datetime(2026, 12, 14, 9, 0)


def small_lot():
    return ParkingLot([ParkingFloor(1, {SlotType.MOTORCYCLE: 1, SlotType.COMPACT: 1,
                                        SlotType.LARGE: 1, SlotType.EV_CHARGING: 1})])


class TestAllocation(unittest.TestCase):
    def test_vehicle_gets_matching_slot(self):
        lot = small_lot()
        self.assertEqual(lot.park(Motorcycle("A1")).slot.slot_type, SlotType.MOTORCYCLE)
        self.assertEqual(lot.park(ElectricVehicle("A2")).slot.slot_type, SlotType.EV_CHARGING)
        self.assertEqual(lot.park(LargeSUV("A3")).slot.slot_type, SlotType.LARGE)

    def test_motorcycle_falls_back_to_bigger_slot(self):
        lot = small_lot()
        lot.park(Motorcycle("A1"))
        self.assertEqual(lot.park(Motorcycle("A2")).slot.slot_type, SlotType.COMPACT)

    def test_suv_never_in_small_slot(self):
        lot = small_lot()
        lot.park(LargeSUV("S1"))
        with self.assertRaises(ParkingFullError):
            lot.park(LargeSUV("S2"))

    def test_lower_floor_preferred(self):
        lot = build_default_lot()
        self.assertEqual(lot.park(CompactCar("C1")).slot.floor, 1)

    def test_duplicate_vehicle_rejected(self):
        lot = small_lot()
        lot.park(CompactCar("X1"))
        with self.assertRaises(DuplicateVehicleError):
            lot.park(CompactCar("x1"))


class TestPricingAndTickets(unittest.TestCase):
    def setUp(self):
        self.p = DynamicHourlyPricing()

    def test_minimum_one_hour(self):
        self.assertEqual(self.p.calculate(CompactCar("A"), T0, T0 + timedelta(minutes=5)), 20.0)

    def test_partial_hour_rounds_up(self):
        self.assertEqual(self.p.calculate(CompactCar("A"), T0, T0 + timedelta(minutes=61)), 40.0)

    def test_peak_surcharge(self):
        t = datetime(2026, 12, 14, 18, 0)
        self.assertEqual(self.p.calculate(CompactCar("A"), t, t + timedelta(hours=1)), 30.0)

    def test_long_stay_discount(self):
        # 7h off-peak: 5*20 + 2*16 = 132
        self.assertEqual(self.p.calculate(CompactCar("A"), T0, T0 + timedelta(hours=7)), 132.0)

    def test_rates_differ_by_vehicle(self):
        out = T0 + timedelta(hours=1)
        self.assertLess(self.p.calculate(Motorcycle("A"), T0, out),
                        self.p.calculate(LargeSUV("A"), T0, out))

    def test_unpark_frees_slot_and_invalidates_ticket(self):
        lot = small_lot()
        t = lot.park(LargeSUV("S1"), T0)
        r = lot.unpark(t.ticket_id, T0 + timedelta(hours=2))
        self.assertEqual(r.fee, 60.0)
        lot.park(LargeSUV("S2"), T0)                      # slot is free again
        with self.assertRaises(InvalidTicketError):
            lot.unpark(t.ticket_id)

    def test_invalid_ticket(self):
        with self.assertRaises(InvalidTicketError):
            small_lot().unpark("NOPE")

    def test_exit_before_entry(self):
        with self.assertRaises(ValueError):
            self.p.calculate(CompactCar("A"), T0, T0 - timedelta(hours=1))


if __name__ == "__main__":
    unittest.main()
