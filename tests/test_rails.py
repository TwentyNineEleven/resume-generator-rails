import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from resume_rails import cli


class RailsTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp())
        self.private = self.temp / "private"
        shutil.copytree(cli.EXAMPLE, self.private)

    def tearDown(self):
        shutil.rmtree(self.temp)

    def test_fictional_resume_validates(self):
        with patch.object(cli, "PRIVATE", self.private):
            report = cli.validate_resume(cli.EXAMPLE / "RESUME.json")
        self.assertTrue(report["passed"], report)

    def test_title_change_is_blocked(self):
        resume = json.loads((cli.EXAMPLE / "RESUME.json").read_text())
        resume["experience"][0]["title"] = "Vice President of Everything"
        path = self.temp / "resume.json"
        path.write_text(json.dumps(resume))
        with patch.object(cli, "PRIVATE", self.private):
            report = cli.validate_resume(path)
        self.assertFalse(report["passed"])
        self.assertTrue(any("title mismatch" in item for item in report["failures"]))

    def test_unknown_source_is_blocked(self):
        resume = json.loads((cli.EXAMPLE / "RESUME.json").read_text())
        resume["experience"][0]["bullets"][0]["source_ids"] = ["made_up"]
        path = self.temp / "resume.json"
        path.write_text(json.dumps(resume))
        with patch.object(cli, "PRIVATE", self.private):
            report = cli.validate_resume(path)
        self.assertFalse(report["passed"])
        self.assertTrue(any("unknown sources" in item for item in report["failures"]))


if __name__ == "__main__":
    unittest.main()
