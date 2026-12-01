import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from tools.transitous_batch import prepare
from tools.transitous_collect import run

RAW = b'{"street_durations":[{}],"transit_durations":[[{"duration":60,"transfers":0}]]}'


class TransitousCollectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name) / "snapshot"
        self.plan = prepare([{"id":"a"},{"id":"b"}], [{"id":"c"}],
                            {"a":{"lat":48,"lon":8}, "b":{"lat":49,"lon":8},
                             "c":{"lat":47,"lon":7}}, "2026-12-05T08:00:00+01:00")

    def test_single_capture_and_resume(self):
        fetch = Mock(return_value=(200,RAW))
        report = run(self.plan,self.folder,base="a",request_fn=fetch)
        self.assertEqual(report["counts"],{"transit_returned":1,"awaiting_capture":1})
        self.assertFalse(report["admission"])
        self.assertTrue((self.folder/"matrix.json").is_file())
        self.assertEqual(len(list((self.folder/"captures").glob("*.json"))),2)
        run(self.plan,self.folder,base="a",request_fn=fetch)
        fetch.assert_called_once()

    def test_stop_on_http_error(self):
        fetch = Mock(return_value=(429,b"rate limited"))
        report = run(self.plan,self.folder,all_bases=True,coordination_reference="synthetic test",
                     limit=2,request_fn=fetch,sleep_fn=Mock())
        fetch.assert_called_once()
        self.assertEqual(report["counts"],{"awaiting_capture":2})
        self.assertEqual(report["local_execution"]["failures"][0]["http_status"],429)
        self.assertEqual(len(list(self.folder.glob("*.failed-body"))),1)

    def test_no_bulk_without_coordination(self):
        fetch = Mock()
        with self.assertRaisesRegex(ValueError,"coordination"):
            run(self.plan,self.folder,all_bases=True,limit=2,request_fn=fetch)
        fetch.assert_not_called()

    def test_invalid_json_does_not_become_evidence(self):
        report = run(self.plan,self.folder,base="a",request_fn=Mock(return_value=(200,b"{}")))
        self.assertEqual(report["counts"],{"awaiting_capture":2})
        self.assertEqual(report["local_execution"]["attempts"],1)
        self.assertTrue(report["local_execution"]["failures"])

    def test_network_error(self):
        report = run(self.plan,self.folder,base="a",request_fn=Mock(side_effect=OSError("DNS")))
        self.assertEqual(report["local_execution"]["failures"][0]["error"],"DNS")
        self.assertIsNone(report["local_execution"]["failures"][0]["http_status"])
