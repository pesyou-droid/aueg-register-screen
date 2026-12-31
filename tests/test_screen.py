import json
import sys
import unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/aueg-register-screen/scripts"))
import screen

ROW = dict(name1="Fiction Staffing GmbH", name2="", name3="", strasse="Example Street", hausnr="1",
           plz="12345", ort="Example City", staat="Deutschland", hauptagenturnummer="000")
QUERY = dict(name="Fiction Staffing GmbH", street="Example Street 1", postal_code="12345",
             city="Example City", country="Deutschland")

class ScreenTests(unittest.TestCase):
    def assess(self, query, rows=None, freshness="fresh"):
        return screen.assess(query, [ROW] if rows is None else rows, {"freshness": freshness})

    def test_parser(self):
        raw = ("processVerleiher(" + json.dumps([ROW]) + ")").encode()
        self.assertEqual(screen.parse_feed(raw, minimum=1), [ROW])
        for bad in [b"evil()", b"processVerleiher([])", b"processVerleiher([{}])", raw + b";evil()"]:
            with self.assertRaises((ValueError, json.JSONDecodeError)):
                screen.parse_feed(bad, minimum=1)

    def test_exact_address(self):
        self.assertEqual(self.assess(QUERY)["status"], "listed_name_address_match")
        self.assertEqual(self.assess(QUERY)["action"], "PRELIMINARY_MATCH_ONLY")

    def test_missing_address(self):
        self.assertEqual(self.assess({"name": QUERY["name"]})["status"], "identity_unverified")

    def test_duplicate(self):
        self.assertEqual(self.assess(QUERY, [ROW, ROW])["status"], "identity_unverified")

    def test_mismatch(self):
        self.assertEqual(self.assess({**QUERY, "city": "Other City"})["status"], "address_mismatch")

    def test_similar_not_exact(self):
        self.assertEqual(self.assess({**QUERY, "name": "Fiction Staffing AG"})["status"], "possible_match")

    def test_not_found_not_illegal(self):
        r = self.assess({"name": "Totally Different Company XYZ"})
        self.assertEqual(r["status"], "not_found")
        self.assertIn("not proof", r["disclaimer"])

    def test_stale(self):
        self.assertEqual(self.assess(QUERY, freshness="stale")["status"], "source_freshness_unverified")

    def test_failure(self):
        with patch.object(screen, "download", side_effect=TimeoutError):
            self.assertEqual(screen.screen_many([QUERY])[0]["status"], "source_unavailable")

    def test_one_download_for_batch(self):
        with patch.object(screen, "download", return_value=([ROW], {"freshness":"fresh"})) as downloader:
            self.assertEqual(len(screen.screen_many([QUERY, QUERY])), 2)
            downloader.assert_called_once()

if __name__ == "__main__":
    unittest.main()
