"""Local console acceptance. All users, passwords, and evidence are synthetic."""
import http.client
import json
import secrets
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from demo.check import DATA, MANIFEST_SHA256, read_verified
from pilot.console import Console
from pilot.teams import ADMIN, EMPLOYEE, LEAD, REVIEWER
from pilot.web import LocalServer

CANDIDATE, OTHER = (s["sha"] for s in read_verified(DATA / "manifest.json", MANIFEST_SHA256)["examples"])


class Workspace(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "local.sqlite3"
        self.s = Console(self.path)
        self.password = secrets.token_urlsafe(24)
        self.code = self.s.setup_code()
        self.owner = self.s.enroll(self.code, self.password, "example", "owner")

    def member(self, name, role, team="general"):
        result = self.s.manage(self.owner, "add", name, role, team)
        return self.s.enroll(result["code"], self.password)

    def test_login_logout_one_time_bootstrap(self):
        self.assertIsNone(self.s.setup_code())
        with self.assertRaises(PermissionError):
            self.s.enroll(self.code, self.password, "clone", "owner")
        self.s.logout(self.owner)
        with self.assertRaises(PermissionError):
            self.s.dashboard(self.owner)
        with self.assertRaises(PermissionError):
            self.s.login("other", "owner", self.password)
        with self.assertRaises(PermissionError):
            self.s.login("example", "owner", self.password + "!")
        self.s.login("example", "owner", self.password)
        raw = self.path.read_bytes()
        for value in (self.password, self.owner, self.code):
            self.assertNotIn(value.encode(), raw)

    def test_activation_bound_to_membership_and_expiry(self):
        code = self.s.manage(self.owner, "add", "a", EMPLOYEE, "general")["code"]
        with self.assertRaises(PermissionError):
            self.s.enroll(code, self.password, "other", "spoofed")
        with patch("pilot.console.time.time", return_value=2**33):
            with self.assertRaises(PermissionError):
                self.s.enroll(code, self.password)
            with self.assertRaises(PermissionError):
                self.s.tasks(self.owner)
        new = self.s.manage(self.owner, "renew", "a")["code"]
        with self.assertRaises(PermissionError):
            self.s.enroll(code, self.password)
        token = self.s.enroll(new, self.password)
        self.assertEqual(self.s.dashboard(token)["me"]["role"], EMPLOYEE)
        with self.assertRaises(PermissionError):
            self.s.enroll(new, self.password)
        with self.assertRaises(PermissionError):
            self.s.manage(self.owner, "renew", "a")

    def test_only_authorized_members_see_report_and_metadata(self):
        a = self.member("one", EMPLOYEE)
        b = self.member("two", EMPLOYEE)
        reviewer = self.member("r", REVIEWER)
        lead = self.member("l", LEAD)
        admin = self.member("admin", ADMIN)
        self.s.simulate_subscription(a, True)
        task = self.s.submit(a, "test", CANDIDATE, reviewer="r")
        before = self.s.get(a, task)
        for user in (reviewer, lead):
            self.assertEqual(self.s.get(user, task), before)
        for user in (b, admin, self.owner):
            self.assertFalse(self.s.dashboard(user)["tasks"])
            with self.assertRaises(LookupError):
                self.s.get(user, task)
        for user in (a, b, admin, reviewer, lead):
            data = self.s.dashboard(user)
            self.assertNotIn("limits", data)
            self.assertNotIn("activity", data)
            self.assertNotIn("token_hash", json.dumps(data))
        foreign = self.s.enroll(self.s.setup_code(True), self.password, "other", "owner")
        self.assertNotIn("one", [m["name"] for m in self.s.dashboard(foreign)["members"]])
        with self.assertRaises(LookupError):
            self.s.get(foreign, task)
        with self.assertRaises(PermissionError):
            self.s.manage(foreign, "revoke", "one")

    def test_move_revoke_and_demotion_invalidate_sessions(self):
        author = self.member("a", EMPLOYEE)
        self.s.simulate_subscription(author, True)
        task = self.s.submit(author, "one", OTHER)
        lead = self.member("boss", LEAD)
        self.s.department(self.owner, "newteam")
        self.assertEqual(self.s.tasks(lead), [task])
        self.s.manage(self.owner, "edit", "boss", LEAD, "newteam")
        with self.assertRaises(PermissionError):
            self.s.tasks(lead)
        self.assertEqual(self.s.tasks(self.s.login("example", "boss", self.password)), [])
        self.s.manage(self.owner, "edit", "a", ADMIN, "newteam")
        admin = self.s.login("example", "a", self.password)
        self.assertEqual(self.s.tasks(admin), [])
        for name in ("owner", "a"):
            with self.assertRaises(PermissionError):
                self.s.manage(admin, "revoke", name)
        with self.assertRaises(PermissionError):
            self.s.manage(admin, "add", "other", ADMIN, "general")
        self.s.manage(self.owner, "revoke", "a")
        with self.assertRaises(PermissionError):
            self.s.login("example", "a", self.password)
        with self.assertRaises(PermissionError):
            self.s.dashboard(admin)

    def test_simulated_budget_is_atomic_and_restart_keeps_report(self):
        self.s.set_policy(self.owner, "owner", allow_api=True)
        self.s.limits(self.owner, 10, 8, 7, 7)
        task = self.s.submit(self.owner, "mix", CANDIDATE, stages={"qa": "api"})
        saved = self.s.get(self.owner, task)
        reopened = Console(self.path)
        self.assertEqual(reopened.submit(self.owner, "mix", CANDIDATE, stages={"qa": "api"}), task)
        self.assertEqual(reopened.get(self.owner, task), saved)
        before = reopened.dashboard(self.owner)["limits"]
        self.assertEqual((before["api_slots"], before["subscription_slots"], before["cents"]), (7, 8, 0))
        with self.assertRaisesRegex(PermissionError, "budget"):
            reopened.submit(self.owner, "over", CANDIDATE, stages={"qa": "api"})
        self.assertEqual(reopened.dashboard(self.owner)["limits"], before)
        self.assertEqual(reopened.tasks(self.owner), [task])

    def test_no_unapproved_api_or_free_pricing(self):
        for bad in [(0, 2, 100, 0), (-2, 0, 0, 0), (True, 1, 1, 1), (1, 1, 1, 0.5)]:
            with self.assertRaises(ValueError):
                self.s.limits(self.owner, *bad)
        self.s.limits(self.owner, 10, 5, 100, 5)
        with self.assertRaises(PermissionError):
            self.s.submit(self.owner, "api", CANDIDATE, route="api")
        self.s.set_policy(self.owner, "owner", allow_api=True)
        self.s.simulate_subscription(self.owner, False)
        with self.assertRaises(PermissionError):
            self.s.submit(self.owner, "sub", CANDIDATE)
        self.assertEqual(self.s.dashboard(self.owner)["limits"]["cents"], 100)

    def test_saved_ready_is_withheld_if_proof_disappears(self):
        task = self.s.submit(self.owner, "one", CANDIDATE)
        with patch("pilot.teams.DATA", self.path.parent / "missing"):
            self.assertFalse(self.s.dashboard(self.owner)["tasks"][0]["ready"])
            with self.assertRaises(ValueError):
                self.s.get(self.owner, task)
            with self.assertRaises(ValueError):
                self.s.submit(self.owner, "one", CANDIDATE)


class LocalHTTP(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.server = LocalServer(Path(folder.name) / "console.sqlite3")
        self.addCleanup(self.server.server_close)
        thread = threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        self.addCleanup(self.server.shutdown)
        self.password = secrets.token_urlsafe(24)
        self.owner = self.server.console.enroll(self.server.console.setup_code(), self.password, "demo", "owner")

    def request(self, path, data=None, token=None, **headers):
        conn = http.client.HTTPConnection(self.server.host, timeout=5)
        h = {"Origin": self.server.origin, "Content-Type": "application/json", "X-Orchestra": "local"}
        if token is not None:
            h["Cookie"] = self.server.cookie_name + "=" + token
        h.update(headers)
        try:
            conn.request("POST" if data is not None else "GET", path,
                         None if data is None else json.dumps(data), h)
            r = conn.getresponse()
            return r.status, r.read(), r.headers
        finally:
            conn.close()

    def test_origin_host_and_content_type(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        for headers in ({"Host": "other.invalid"}, {"Origin": "null"},
                        {"X-Orchestra": ""}, {"Content-Type": "text/plain"}):
            self.assertEqual(self.request("/api/logout", {}, self.owner, **headers)[0], 403)
        self.assertEqual(self.request("/api/dashboard")[0], 401)
        self.assertEqual(self.request("/api/dashboard", token=self.owner)[0], 200)
        self.assertEqual(self.request("/api/tasks", {"payload": "a"*9000}, self.owner)[0], 413)
        self.assertEqual(self.request("/private.db")[0], 404)
        self.assertEqual(self.request("/api/tasks", {"company": "other"}, self.owner)[0], 400)

    def test_download_and_logout(self):
        status, body, h = self.request("/api/login", dict(company="demo", name="owner", password=self.password))
        self.assertEqual(status, 200)
        self.assertEqual(body, b"{}")
        self.assertIn("HttpOnly", h["Set-Cookie"])
        self.assertIn("SameSite=Strict", h["Set-Cookie"])
        _, body, _ = self.request("/api/tasks", dict(request_id="test", sha=OTHER), self.owner)
        url = "/api/reports/" + json.loads(body)["id"] + ".md"
        status, report, headers = self.request(url, token=self.owner)
        self.assertEqual(status, 200)
        self.assertIn(b"# BLOCKED", report)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn("attachment", headers["Content-Disposition"])
        peer = self.server.console.enroll(self.server.console.setup_code(True), self.password, "second", "owner")
        for path in (url, url[:-3]):
            self.assertEqual(self.request(path, token=peer)[0], 404)
        self.assertEqual(self.request("/api/logout", {}, self.owner)[0], 200)
        self.assertEqual(self.request(url, token=self.owner)[0], 401)

    def test_no_public_registration_or_credentials_in_task(self):
        self.assertEqual(self.request("/api/enroll", dict(code="X"*32, password=self.password))[0], 403)
        self.assertEqual(self.request("/api/tasks", dict(request_id="test", sha=OTHER,
                                                         api_key="forbidden"), self.owner)[0], 400)
        self.assertEqual(self.server.console.tasks(self.owner), [])

    def test_rate_limit(self):
        for i in range(20):
            self.assertEqual(self.request("/api/enroll", {"code": "bad", "password": "bad"})[0], 403)
        self.assertEqual(self.request("/api/login", {})[0], 429)
