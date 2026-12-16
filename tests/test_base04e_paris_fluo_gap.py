import json
import unittest

from tools.base04e_paris_fluo_gap import QUEUE, load_queue, number, station, seconds


class Base04EFluoGapTests(unittest.TestCase):
    def test_queue(self):
        self.assertEqual(len(load_queue(json.loads(QUEUE.read_text()))), 33)

    def test_exact_rail_id(self):
        self.assertEqual(number("SNCF:OCESN0832035F12792007:2624561"), "832035")
        self.assertIsNone(number("SNCF:OCESN832035ROUTIER:123"))
        self.assertIsNone(station({"stop_id": "SNCF:OCETrainTER87214122", "parent_station": "ST:other"}))
        self.assertEqual(station({"stop_id": "SNCF:OCETrainTER87214122", "parent_station": "ST:142050"}), "benfeld")

    def test_clock(self):
        self.assertEqual(seconds("20:37:00"), 74220)
        with self.assertRaises(ValueError):
            seconds("20:60:00")
