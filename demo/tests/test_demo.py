"""Run from the repository root with python3 -m unittest discover -s demo/tests."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from demo import check


ROOT = Path(__file__).resolve().parents[2]
POLICY = check.read_verified(check.DATA / "manifest.json", check.MANIFEST_SHA256)
READY, STALE = POLICY["examples"]


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        space = tempfile.TemporaryDirectory()
        self.addCleanup(space.cleanup)
        self.data = shutil.copytree(check.DATA, Path(space.name) / "v1")

    def blocked(self, reason):
        output, code = check.report(READY["sha"], self.data)
        self.assertEqual(code, 1)
        self.assertTrue(output.startswith("# BLOCKED\n"))
        self.assertNotIn(check.READY, output)
        self.assertIn(reason, output)

    def test_published_reports_reproduce_except_for_clock(self):
        self.assertEqual(set(POLICY["required"]), {"unit-tests", "review"})
        self.assertEqual([READY["status"], STALE["status"]], [check.READY, check.BLOCKED])
        for case in POLICY["examples"]:
            with self.subTest(case=case["report"]):
                snapshot = ROOT / "demo" / "reports" / (case["report"] + ".md")
                saved = snapshot.read_text(encoding="utf-8")
                when = re.search(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", saved).group()
                output, code = check.report(case["sha"], self.data, when)
                self.assertEqual(output, saved)
                self.assertEqual(code, case["exit_code"])
                self.assertTrue(output.startswith("# " + case["status"] + "\n"))
                self.assertIn(case["sha"], output)
                for name, digest in POLICY["required"].items():
                    self.assertIn(name, output)
                    self.assertIn(digest, output)

    def test_stale_pass_does_not_count(self):
        output, code = check.report(STALE["sha"], self.data)
        self.assertEqual(code, 1)
        self.assertEqual(output.count(READY["sha"]), 2)
        self.assertEqual(output.count("PASS · SHA MISMATCH"), 2)
        self.assertIn("0/2", output)

    def test_unlisted_commit_uses_the_requested_sha(self):
        output, code = check.report("a" * 40, self.data)
        self.assertEqual(code, 1)
        self.assertIn("a" * 40, output)
        self.assertIn("SHA MISMATCH", output)

    def test_missing_evidence(self):
        (self.data / "review.json").unlink()
        self.blocked("review — Missing")

    def test_tampered_pass(self):
        path = self.data / "unit-tests.json"
        path.write_bytes(path.read_bytes() + b" ")
        self.blocked("unit-tests — SHA-256 mismatch")

    def test_swapped_artifact(self):
        shutil.copyfile(self.data / "review.json", self.data / "unit-tests.json")
        self.blocked("SHA-256 mismatch")

    def test_symlink_with_correct_bytes(self):
        original = self.data / "review.json"
        copy = original.rename(self.data.parent / "external")
        try:
            original.symlink_to(copy)
        except OSError as error:
            self.skipTest(str(error))
        self.blocked("unsafe file")

    def test_policy_cannot_drop_a_check_or_rehash_tampered_proof(self):
        path = self.data / "manifest.json"
        for raw in (b"{}", b'{"version":1,"required":{}}',
                    json.dumps({**POLICY, "required": {"review": "0" * 64}}).encode(),
                    path.read_bytes().replace(b'"required":', b'"required":{},"required":')):
            path.write_bytes(raw)
            self.blocked("manifest.json")
        path.unlink()
        self.blocked("manifest.json")

    def test_even_a_pinned_proof_must_pass_and_match_identity(self):
        # Exercise semantic checks independently of the normal byte-integrity gate.
        path = self.data / "review.json"
        original = json.loads(path.read_bytes())
        for changes, reason in [
            ({"result": "completed"}, "No explicit PASS"),
            ({"result": "FAIL"}, "No explicit PASS"),
            ({"sha": STALE["sha"]}, "SHA MISMATCH"),
            ({"check": "unit-tests"}, "Invalid check"),
            ({"sha": READY["sha"][:7]}, "Invalid check"),
        ]:
            with self.subTest(changes=changes):
                path.write_text(json.dumps({**original, **changes}), encoding="utf-8")
                policy = json.loads((check.DATA / "manifest.json").read_bytes())
                policy["required"]["review"] = hashlib.sha256(path.read_bytes()).hexdigest()
                raw = json.dumps(policy).encode()
                (self.data / "manifest.json").write_bytes(raw)
                with patch.object(check, "MANIFEST_SHA256", hashlib.sha256(raw).hexdigest()):
                    self.blocked(reason)

    def test_cli_rejects_partial_sha_and_refs_without_a_verdict(self):
        for arg in ("main", READY["sha"][:8], "x" * 40, ""):
            result = subprocess.run([sys.executable, "-I", str(ROOT / "demo/check.py"), arg],
                                    capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")

    def test_isolated_cli_needs_only_script_and_evidence(self):
        # No installed packages, .git, settings, provider, precomputed output or account.
        script = shutil.copy(check.__file__, self.data.parent)
        for example in POLICY["examples"]:
            with self.subTest(case=example["report"]):
                run = subprocess.run([sys.executable, "-I", "-S", script, example["sha"]],
                                     cwd=self.data.parent, env={}, capture_output=True, timeout=5)
                self.assertEqual(run.returncode, example["exit_code"], run.stderr)
                self.assertIn(example["status"], run.stdout.decode("utf-8"))
