from unittest import TestCase
from tools.data37_crossfeed_candidates import hub_mapping
from tools.data52_swiss_return_scan import SCOPE, SPECS, TARGETS


class Data52SwissReturnTest(TestCase):
    def test_exact_direction_and_station_identity(self):
        self.assertEqual(SCOPE, {("lauterbrunnen", "strasbourg"), ("lauterbrunnen", "mulhouse")})
        self.assertEqual(TARGETS, {"strasbourg", "mulhouse"})
        stops = {sid: {"stop_id": sid, "stop_name": name} for sid, name in (
            ("8507384", "Lauterbrunnen"), ("8507492", "Interlaken Ost"),
            ("8507493", "Interlaken West"), ("8507380", "Lauterbrunnen"),
            ("ch:1:sloid:7492:0:1", "Interlaken Ost"),
            ("ch:1:sloid:7493", "Interlaken Ost"))}
        self.assertEqual(hub_mapping("swiss", stops, hub_specs=SPECS), {
            "8507384": "lauterbrunnen", "8507492": "interlaken_ost",
            "ch:1:sloid:7492:0:1": "interlaken_ost"})
