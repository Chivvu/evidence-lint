import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from evidence_lint import validate


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.bundle = {
            "sources": [{"id": "s1", "text": "The sample has  café\n  data.", "url": "https://example.org/dataset"}],
            "claims": [{"text": "A sample exists.", "citations": [{"source_id": "s1", "quote": "cafe\u0301 data"}]}],
        }

    def codes(self):
        return [i.code for i in validate(self.bundle)]

    def test_normalization(self):
        self.assertEqual(self.codes(), [])

    def test_unknown_reference(self):
        self.bundle["claims"][0]["citations"][0]["source_id"] = "unknown"
        self.assertIn("unknown_source", self.codes())

    def test_invalid_quote(self):
        self.bundle["claims"][0]["citations"][0]["quote"] = "invented"
        self.assertIn("quote_not_found", self.codes())

    def test_required_quote(self):
        del self.bundle["claims"][0]["citations"][0]["quote"]
        self.assertEqual(self.codes(), [])
        self.assertIn("missing_quote", [i.code for i in validate(self.bundle, require_quotes=True)])

    def test_duplicate_source(self):
        self.bundle["sources"].append(copy.deepcopy(self.bundle["sources"][0]))
        self.assertIn("duplicate_source_id", self.codes())

    def test_duplicate_citation(self):
        self.bundle["claims"][0]["citations"] *= 2
        self.assertIn("duplicate_citation", self.codes())

    def test_credentials_in_url(self):
        self.bundle["sources"][0]["url"] = "https://name:password@example.org"
        self.assertIn("invalid_source_url", self.codes())

    def test_unhashable_reference(self):
        self.bundle["claims"][0]["citations"][0]["source_id"] = []
        self.assertIn("unknown_source", self.codes())

    def test_missing_citations(self):
        self.bundle["claims"][0]["citations"] = []
        self.assertIn("missing_citations", self.codes())

    def test_bad_bundle(self):
        self.assertEqual(validate(None)[0].code, "invalid_bundle")

    def test_cli_exit_codes(self):
        cmd = [sys.executable, "-m", "evidence_lint", "-", "--json"]
        ok = subprocess.run(cmd, input=json.dumps(self.bundle), text=True, capture_output=True)
        self.assertEqual(ok.returncode, 0)
        self.assertTrue(json.loads(ok.stdout)["valid"])
        bad = subprocess.run(cmd, input='{}', text=True, capture_output=True)
        self.assertEqual(bad.returncode, 1)
        corrupt = subprocess.run(cmd, input='{', text=True, capture_output=True)
        self.assertEqual(corrupt.returncode, 2)


if __name__ == "__main__":
    unittest.main()
