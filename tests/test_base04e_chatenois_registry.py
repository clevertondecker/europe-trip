import unittest
from tools.base04e_chatenois_registry import validate_registry, validate_direction, TARGETS
from tools.base04e_chatenois_feeder import active

class ChatenoisRegistryTests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(len(TARGETS),5)
        self.assertNotIn("paris",TARGETS)
        with self.assertRaises(ValueError):
            validate_direction({"destination_id":"paris","direction":"outbound","service_date":"2027-01-11"})

    def test_calendar_exception_is_direction_independent_but_date_specific(self):
        c={"calendar":[],"calendar_dates":[{"service_id":"a","date":"20270111","exception_type":"1"}]}
        self.assertTrue(active(c,"2027-01-11","a"))
        self.assertFalse(active(c,"2027-01-12","a"))
