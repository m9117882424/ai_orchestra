"""Opt-in local team pilot. No production DB, provider adapter or outbound I/O."""

import hashlib
import json
import re
import secrets
import sqlite3
from contextlib import contextmanager
from uuid import uuid4

from demo.check import DATA, READY, SHA, report, verify

OWNER, ADMIN, LEAD, EMPLOYEE, REVIEWER = "owner", "admin", "lead", "employee", "reviewer"
SUBSCRIPTION, API = "subscription", "api"
STAGES = ("architect", "qa", "reviewer")
CREATORS = (OWNER, LEAD, EMPLOYEE)
MAX_TASKS = 10  # Per demo member. Each demo lives in a new local database.
LABEL = re.compile(r"[A-Za-z0-9_-]{1,48}")

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
    id TEXT PRIMARY KEY,
    subscription_slots INTEGER NOT NULL DEFAULT 0 CHECK(subscription_slots >= 0),
    api_slots INTEGER NOT NULL DEFAULT 0 CHECK(api_slots >= 0)
);
CREATE TABLE IF NOT EXISTS members (
    token_hash TEXT PRIMARY KEY,
    company TEXT NOT NULL REFERENCES companies(id),
    name TEXT NOT NULL, team TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('owner','admin','lead','employee','reviewer')),
    active INTEGER NOT NULL DEFAULT 1,
    personal_subscription INTEGER NOT NULL DEFAULT 0,
    UNIQUE(company, name)
);
CREATE TABLE IF NOT EXISTS policies (
    company TEXT NOT NULL REFERENCES companies(id),
    role TEXT NOT NULL,
    preferred TEXT NOT NULL,
    api_allowed INTEGER NOT NULL,
    PRIMARY KEY(company, role)
);
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    company TEXT NOT NULL, team TEXT NOT NULL, author TEXT NOT NULL, reviewer TEXT,
    request_id TEXT NOT NULL, payload TEXT NOT NULL, routes TEXT NOT NULL,
    report TEXT NOT NULL, digest TEXT NOT NULL,
    created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(company, author) REFERENCES members(company, name),
    FOREIGN KEY(company, reviewer) REFERENCES members(company, name),
    UNIQUE(company, author, request_id)
);
"""


def fingerprint(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def label(value):
    if not isinstance(value, str) or not LABEL.fullmatch(value):
        raise ValueError("Invalid demo identifier")
    return value


def require(condition):
    if not condition:
        raise PermissionError("Access denied")


def provision(db, company, name, role, team):
    token = secrets.token_urlsafe(32)
    db.execute("INSERT INTO members(token_hash, company, name, role, team) VALUES(?,?,?,?,?)",
               (fingerprint(token), company, label(name), role, label(team)))
    return token


def report_valid(task):
    if fingerprint(task["report"]) != task["digest"]:
        return False
    if task["report"].startswith(f"# {READY}\n"):
        requested = json.loads(task["payload"])[0]
        rows, blockers = verify(DATA, requested)
        return bool(rows) and not blockers
    return True


class Teams:
    """Local service boundary. Only the trusted operator has filesystem access."""

    def __init__(self, path):
        self.path = path
        with self.transaction() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        finally:
            db.close()  # Uncommitted writes roll back, including quota reservations.

    def bootstrap(self, company, name):
        """Trusted provisioning only. No public registration or external invitations."""
        with self.transaction() as db:
            db.execute("INSERT INTO companies(id) VALUES(?)", (label(company),))
            return provision(db, company, name, OWNER, "owners")

    @contextmanager
    def authenticated(self, token):
        with self.transaction() as db:
            require(isinstance(token, str) and len(token) == 43)
            user = db.execute("SELECT * FROM members WHERE token_hash=? AND active=1",
                              (fingerprint(token),)).fetchone()
            require(user is not None)
            yield db, user

    def add_member(self, token, name, role, team):
        with self.authenticated(token) as (db, user):
            allowed = {OWNER: (ADMIN, LEAD, EMPLOYEE, REVIEWER),
                       ADMIN: (LEAD, EMPLOYEE, REVIEWER)}
            require(role in allowed.get(user["role"], ()))
            return provision(db, user["company"], name, role, team)

    def revoke(self, token, name):
        with self.authenticated(token) as (db, user):
            require(user["role"] in (OWNER, ADMIN))
            target = db.execute("SELECT * FROM members WHERE company=? AND name=? AND active=1",
                                (user["company"], name)).fetchone()
            require(target is not None and target["role"] != OWNER)
            require(user["role"] == OWNER or target["role"] != ADMIN)
            db.execute("UPDATE members SET active=0 WHERE token_hash=?", (target["token_hash"],))

    def simulate_subscription(self, token, connected):
        """Synthetic personal connection flag. Never accepts provider credentials."""
        with self.authenticated(token) as (db, user):
            require(user["role"] in CREATORS and type(connected) is bool)
            db.execute("UPDATE members SET personal_subscription=? WHERE token_hash=?",
                       (connected, user["token_hash"]))

    def set_limits(self, token, subscription, api=0):
        """Remaining simulated stage slots, never money or actual token counts."""
        with self.authenticated(token) as (db, user):
            require(user["role"] == OWNER)
            if not all(type(n) is int and 0 <= n <= 1000 for n in (subscription, api)):
                raise ValueError("Invalid slot limit")
            db.execute("UPDATE companies SET subscription_slots=?, api_slots=? WHERE id=?",
                       (subscription, api, user["company"]))

    def set_policy(self, token, role, preferred=SUBSCRIPTION, *, allow_api=False):
        with self.authenticated(token) as (db, user):
            require(user["role"] == OWNER)
            if (role not in CREATORS or preferred not in (SUBSCRIPTION, API)
                    or type(allow_api) is not bool or (preferred == API and not allow_api)):
                raise ValueError("Invalid role policy")
            db.execute("INSERT INTO policies VALUES(?,?,?,?) ON CONFLICT(company,role) "
                       "DO UPDATE SET preferred=excluded.preferred, api_allowed=excluded.api_allowed",
                       (user["company"], role, preferred, allow_api))

    @staticmethod
    def _reserve(db, user, route, stages):
        company = user["company"]
        policy = db.execute("SELECT * FROM policies WHERE company=? AND role=?",
                            (company, user["role"])).fetchone()
        require(policy is not None)
        default = policy["preferred"] if route is None else route
        plan = {stage: stages.get(stage, default) for stage in STAGES}
        paid = list(plan.values()).count(API)
        sub = len(plan) - paid
        if paid and not policy["api_allowed"]:
            raise PermissionError("API not permitted for this role")
        if sub and not user["personal_subscription"]:
            raise PermissionError("Personal subscription unavailable")
        result = db.execute(
            "UPDATE companies SET subscription_slots=subscription_slots-?, api_slots=api_slots-? "
            "WHERE id=? AND subscription_slots>=? AND api_slots>=?",
            (sub, paid, company, sub, paid))
        if result.rowcount != 1:
            raise PermissionError("Insufficient demo slots. No fallback")
        return plan

    def submit(self, token, request_id, sha, *, route=None, stages=None, reviewer=None):
        """Freeze a simulated route plan alongside the independent offline report."""
        label(request_id)
        if reviewer is not None:
            label(reviewer)
        if not isinstance(sha, str) or not SHA.fullmatch(sha):
            raise ValueError("Invalid SHA")
        stages = {} if stages is None else stages
        if (not isinstance(stages, dict) or not set(stages).issubset(STAGES)
                or route not in (None, API, SUBSCRIPTION)
                or any(v not in (API, SUBSCRIPTION) for v in stages.values())):
            raise ValueError("Unknown route or stage")
        payload = json.dumps([sha, route, stages, reviewer], sort_keys=True)
        with self.authenticated(token) as (db, user):
            require(user["role"] in CREATORS)
            identity = (user["company"], user["name"])
            existing = db.execute(
                "SELECT * FROM tasks WHERE company=? AND author=? AND request_id=?",
                (*identity, request_id)).fetchone()
            if existing:
                if existing["payload"] != payload:
                    raise ValueError("Request ID already used for different inputs")
                if not report_valid(existing):
                    raise ValueError("Report integrity check failed")
                return existing["id"]
            count = db.execute("SELECT count(*) FROM tasks WHERE company=? AND author=?",
                               identity).fetchone()[0]
            require(count < MAX_TASKS)
            if reviewer:
                require(db.execute("SELECT 1 FROM members WHERE company=? AND name=? "
                                   "AND role='reviewer' AND active=1",
                                   (user["company"], reviewer)).fetchone() is not None)
            plan = self._reserve(db, user, route, stages)
            content, _ = report(sha)
            task_id = str(uuid4())
            db.execute(
                "INSERT INTO tasks(id,company,team,author,reviewer,request_id,payload,routes,"
                "report,digest) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (task_id, user["company"], user["team"], user["name"], reviewer, request_id,
                 payload, json.dumps(plan, sort_keys=True), content, fingerprint(content)))
            return task_id

    @staticmethod
    def _scope(user):
        # Use the same SQL predicate for collection and direct report access.
        return ("company=? AND ((author=? AND ? IN ('owner','lead','employee')) OR (?='lead' AND team=?) OR "
                "(?='reviewer' AND reviewer=?))",
                (user["company"], user["name"], user["role"], user["role"], user["team"],
                 user["role"], user["name"]))

    def tasks(self, token):
        with self.authenticated(token) as (db, user):
            where, args = self._scope(user)
            return [row["id"] for row in db.execute(
                f"SELECT id FROM tasks WHERE {where} ORDER BY created,id", args)]

    def get(self, token, task_id):
        with self.authenticated(token) as (db, user):
            where, args = self._scope(user)
            task = db.execute(f"SELECT * FROM tasks WHERE {where} AND id=?",
                              (*args, task_id)).fetchone()
            if task is None:
                raise LookupError("Task unavailable")
            if not report_valid(task):
                raise ValueError("Report integrity check failed")
            return {"id": task_id, "simulated_routes": json.loads(task["routes"]),
                    "report": task["report"], "sha256": task["digest"]}
