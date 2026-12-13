import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from demo.check import DATA, MANIFEST_SHA256, read_verified
from pilot.teams import ADMIN, API, EMPLOYEE, LEAD, OWNER, REVIEWER, SUBSCRIPTION, Teams

READY, STALE = [i["sha"] for i in read_verified(DATA / "manifest.json", MANIFEST_SHA256)["examples"]]


class PilotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "pilot.db"
        self.s = Teams(self.path)
        self.owner = self.s.bootstrap("sample", "owner")
        self.admin = self.s.add_member(self.owner, "admin", ADMIN, "ops")
        self.lead = self.s.add_member(self.admin, "lead", LEAD, "a")
        self.other_lead = self.s.add_member(self.admin, "else", LEAD, "b")
        self.staff = self.s.add_member(self.admin, "alice", EMPLOYEE, "a")
        self.peer = self.s.add_member(self.admin, "bob", EMPLOYEE, "a")
        self.rev = self.s.add_member(self.admin, "review", REVIEWER, "b")
        self.s.set_limits(self.owner, 12, 12)
        self.s.set_policy(self.owner, EMPLOYEE)
        self.s.simulate_subscription(self.staff, True)
        self.s.simulate_subscription(self.peer, True)

    def test_permissions_and_direct_lookup(self):
        a = self.s.submit(self.staff, "one", READY, reviewer="review")
        b = self.s.submit(self.peer, "one", STALE)
        self.assertIn("# BLOCKED", self.s.get(self.peer, b)["report"])
        for token, visible in [(self.staff, [a]), (self.peer, [b]), (self.lead, [a, b]),
                               (self.other_lead, []), (self.rev, [a]), (self.admin, []),
                               (self.owner, [])]:
            self.assertCountEqual(self.s.tasks(token), visible)
            for task in (a, b):
                if task in visible:
                    self.assertEqual(self.s.get(token, task)["id"], task)
                else:
                    with self.assertRaises(LookupError):
                        self.s.get(token, task)

    def test_same_names_in_second_company_do_not_grant_access(self):
        a = self.s.submit(self.staff, "a", READY, reviewer="review")
        owner = self.s.bootstrap("other", "owner")
        for name, role in [("alice", EMPLOYEE), ("lead", LEAD), ("review", REVIEWER)]:
            outsider = self.s.add_member(owner, name, role, "a")
            self.assertEqual(self.s.tasks(outsider), [])
            with self.assertRaises(LookupError):
                self.s.get(outsider, a)

    def test_revoke_and_reject_unknown_or_stored_credential(self):
        a = self.s.submit(self.staff, "one", READY, reviewer="review")
        self.s.revoke(self.admin, "review")
        with self.assertRaises(PermissionError):
            self.s.get(self.rev, a)
        with self.assertRaises(PermissionError):
            self.s.submit(self.staff, "two", READY, reviewer="review")
        self.assertNotIn(self.staff.encode(), self.path.read_bytes())
        for token in ("", "x" * 43, self.rev, None):
            with self.assertRaises(PermissionError):
                self.s.tasks(token)

    def test_no_promotion_or_budget_escalation(self):
        for token in (self.admin, self.lead, self.staff, self.rev):
            with self.assertRaises(PermissionError):
                self.s.set_limits(token, 3, 100)
            with self.assertRaises(PermissionError):
                self.s.set_policy(token, EMPLOYEE, API, allow_api=True)
            with self.assertRaises(PermissionError):
                self.s.add_member(token, "new", ADMIN, "a")
            with self.assertRaises(PermissionError):
                self.s.revoke(token, "owner")
        with self.assertRaises(PermissionError):
            self.s.add_member(self.owner, "second", OWNER, "a")
        for token in (self.rev, self.admin):
            with self.assertRaises(PermissionError):
                self.s.submit(token, "one", READY)
        with self.assertRaises(PermissionError):
            self.s.submit(self.staff, "one", READY, reviewer="alice")

    def test_role_task_stage_precedence_and_snapshot(self):
        self.s.set_policy(self.owner, EMPLOYEE, API, allow_api=True)
        first = self.s.submit(self.staff, "one", READY)
        second = self.s.submit(self.staff, "two", READY, route=SUBSCRIPTION, stages={"qa": API})
        self.s.set_policy(self.owner, EMPLOYEE)
        self.assertEqual(set(self.s.get(self.staff, first)["simulated_routes"].values()), {API})
        self.assertEqual(self.s.get(self.staff, second)["simulated_routes"],
                         {"architect": SUBSCRIPTION, "qa": API, "reviewer": SUBSCRIPTION})
        with self.assertRaises(PermissionError):
            self.s.submit(self.staff, "three", READY, stages={"qa": API})

    def test_api_requires_grant_and_available_slots(self):
        with self.assertRaises(PermissionError):
            self.s.submit(self.staff, "one", READY, route=API)
        self.s.set_policy(self.owner, EMPLOYEE, allow_api=True)
        self.s.set_limits(self.owner, 3, 0)
        with self.assertRaises(PermissionError):
            self.s.submit(self.staff, "one", READY, stages={"qa": API})
        self.assertEqual(self.s.tasks(self.staff), [])
        self.s.submit(self.staff, "one", READY)

    def test_no_paid_fallback_or_borrowed_subscription(self):
        self.s.set_policy(self.owner, EMPLOYEE, allow_api=True)
        self.s.simulate_subscription(self.staff, False)
        with self.assertRaises(PermissionError):
            self.s.submit(self.staff, "one", READY)
        self.s.simulate_subscription(self.staff, True)
        self.s.set_limits(self.owner, 2, 3)
        with self.assertRaises(PermissionError):
            self.s.submit(self.staff, "one", READY)
        self.assertEqual(self.s.tasks(self.staff), [])
        self.s.submit(self.staff, "manual", READY, route=API)

    def test_unknown_policy_or_input(self):
        with self.assertRaises(PermissionError):
            self.s.submit(self.lead, "missing", READY)
        for fields in ({"route": "auto"}, {"route": ""}, {"stages": {"qa": "auto"}},
                       {"stages": {"unknown": API}}, {"stages": []}):
            with self.assertRaises(ValueError):
                self.s.submit(self.staff, "x", READY, **fields)
        for n in (-1, 1001, True, 0.2):
            with self.assertRaises(ValueError):
                self.s.set_limits(self.owner, n)

    def test_atomic_retry_race_and_reopen_in_another_process(self):
        self.s.set_limits(self.owner, 3)
        with ThreadPoolExecutor(4) as pool:
            ids = list(pool.map(lambda _: self.s.submit(self.staff, "same", READY), range(4)))
        self.assertEqual(len(set(ids)), 1)
        original = self.s.get(self.staff, ids[0])
        # A fresh interpreter gets only the synthetic token via stdin.
        code = ("from pilot.teams import Teams; import sys; s=Teams(sys.argv[1]); "
                "t=input(); k=s.submit(t,'same',sys.argv[2]); print(k,s.get(t,k)['sha256'])")
        child = subprocess.run([sys.executable, "-c", code, str(self.path), READY],
                               input=self.staff, capture_output=True, text=True, check=True, timeout=5)
        self.assertEqual(child.stdout.split(), [ids[0], original["sha256"]])
        with self.assertRaises(ValueError):
            self.s.submit(self.staff, "same", STALE)
        with self.assertRaises(ValueError):
            self.s.submit(self.staff, "same", READY, route=API)
        with self.assertRaises(PermissionError):
            self.s.submit(self.peer, "other", READY)

    def test_failure_rolls_back_slots(self):
        self.s.set_limits(self.owner, 3)
        with patch("pilot.teams.report", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.s.submit(self.staff, "failure", READY)
        self.assertEqual(self.s.tasks(self.staff), [])
        self.s.submit(self.peer, "after", READY)

    def test_reject_corrupt_saved_report(self):
        a = self.s.submit(self.staff, "one", STALE)
        with self.s.transaction() as db:
            db.execute("UPDATE tasks SET report='READY' WHERE id=?", (a,))
        with self.assertRaises(ValueError):
            self.s.get(self.staff, a)

    def test_bound_per_member_and_no_duplicate_accounts(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.s.add_member(self.admin, "alice", LEAD, "other")
        self.s.set_limits(self.owner, 100)
        for i in range(10):
            self.s.submit(self.staff, str(i), READY)
        with self.assertRaises(PermissionError):
            self.s.submit(self.staff, "limit", READY)
        self.assertEqual(len(self.s.tasks(self.staff)), 10)
        self.s.submit(self.peer, "ok", READY)
