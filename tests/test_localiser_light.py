import json
import tempfile
import unittest
from pathlib import Path

from localiser_light.engine import analyse, detect_region, regionalise
from localiser_light.cli import main


class LocaliserLightTests(unittest.TestCase):
    def test_au_rewrite_is_conservative(self):
        result = regionalise("Our practice areas include criminal law. Check defences near the sidewalk color.", region="au")
        self.assertIn("practice areas", result.text)
        self.assertIn("Check defences", result.text)
        self.assertIn("footpath colour", result.text)

    def test_context_positive_cases(self):
        result = regionalise("She plans to practice law and paid by bank check.", region="au")
        self.assertIn("practise law", result.text)
        self.assertIn("bank cheque", result.text)

    def test_detect_region(self):
        payload = detect_region("I topped up my Opal card before Woolies.")
        self.assertEqual(payload["candidates"][0]["region"], "au")
        self.assertGreater(payload["candidates"][0]["score"], 0)

    def test_analyse(self):
        payload = analyse("Qantas mentioned smoko.")
        terms = {item["term"] for item in payload["non_baseline"]}
        self.assertIn("Qantas", terms)
        self.assertIn("smoko", terms)

    def test_install_skill_to_target(self):
        with tempfile.TemporaryDirectory() as td:
            code = main(["install-skill", "--target", td, "--force"])
            self.assertEqual(code, 0)
            self.assertTrue((Path(td) / "localiser-light" / "SKILL.md").exists())


if __name__ == "__main__":
    unittest.main()
