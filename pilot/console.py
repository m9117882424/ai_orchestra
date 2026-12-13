"""Private, synthetic workspace accounts on top of the offline Teams service."""
import hashlib
import json
import secrets
import time
from contextlib import contextmanager

from demo.check import READY
from . import dialogue, telegram
from .teams import (
    ADMIN, API, CREATORS, EMPLOYEE, LEAD, MAX_TASKS, OWNER, REVIEWER, SUBSCRIPTION,
    Teams, fingerprint, label, provision, report_valid, require,
)

SESSION_TIME = 8 * 3600
CODE_TIME = 15 * 60
SCHEMA = """
CREATE TABLE IF NOT EXISTS departments (
    company TEXT NOT NULL REFERENCES companies(id), team TEXT NOT NULL,
    PRIMARY KEY(company, team)
);
CREATE TABLE IF NOT EXISTS credentials (
    member TEXT PRIMARY KEY REFERENCES members(token_hash),
    salt BLOB NOT NULL, digest BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS codes (
    digest TEXT PRIMARY KEY, member TEXT UNIQUE REFERENCES members(token_hash),
    expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    digest TEXT PRIMARY KEY, member TEXT NOT NULL REFERENCES members(token_hash),
    expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS budgets (
    company TEXT PRIMARY KEY REFERENCES companies(id),
    cents INTEGER NOT NULL DEFAULT 0 CHECK(cents>=0),
    per_stage INTEGER NOT NULL DEFAULT 0 CHECK(per_stage>=0)
);
CREATE TABLE IF NOT EXISTS activity (
    seq INTEGER PRIMARY KEY, company TEXT NOT NULL REFERENCES companies(id),
    actor TEXT NOT NULL, action TEXT NOT NULL, subject TEXT NOT NULL,
    created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def derive(password, salt):
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        raise ValueError("password_length")
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1,
                          maxmem=64 * 1024**2, dklen=32)


def log(db, company, actor, action, subject=""):
    db.execute("INSERT INTO activity(company,actor,action,subject) VALUES(?,?,?,?)",
               (company, actor, action, subject))


def new_session(db, member):
    raw = secrets.token_urlsafe(32)
    db.execute("DELETE FROM sessions WHERE expires<=?", (int(time.time()),))
    db.execute("INSERT INTO sessions VALUES(?,?,?)",
               (fingerprint(raw), member, int(time.time()) + SESSION_TIME))
    return raw


def check_budget(sub, api, cents, per_stage):
    for n, maximum in [(sub, 1000), (api, 1000), (cents, 1000000), (per_stage, 100000)]:
        if type(n) is not int or n < 0 or n > maximum:
            raise ValueError("limits")
    if api and not per_stage:
        raise ValueError("limits")


class Console(Teams):
    """Only HTTP sessions can reach inherited task operations. Never expose raw member tokens."""

    def __init__(self, path):
        super().__init__(path)
        with self.transaction() as db:
            db.executescript(SCHEMA + dialogue.SCHEMA + telegram.SCHEMA)

    def setup_code(self, force=False):
        """Local operator only. The network interface cannot issue setup codes."""
        with self.transaction() as db:
            if not force and db.execute("SELECT 1 FROM companies").fetchone():
                return None
            db.execute("DELETE FROM codes WHERE member IS NULL")
            return self._code(db, None)

    @staticmethod
    def _code(db, member):
        code = secrets.token_urlsafe(24)
        db.execute("INSERT INTO codes VALUES(?,?,?)",
                   (fingerprint(code), member, int(time.time()) + CODE_TIME))
        return code

    def enroll(self, code, password, company=None, name=None):
        require(isinstance(code, str) and len(code) == 32)
        with self.transaction() as db:
            row = db.execute("SELECT member FROM codes WHERE digest=? AND expires>?",
                             (fingerprint(code), int(time.time()))).fetchone()
            require(row is not None)
            salt = secrets.token_bytes(16)
            password_hash = derive(password, salt)
            member = row["member"]
            if member is None:
                company, name = label(company), label(name)
                db.execute("INSERT INTO companies(id,subscription_slots) VALUES(?,30)", (company,))
                db.execute("INSERT INTO departments VALUES(?, 'general')", (company,))
                db.execute("INSERT INTO budgets(company) VALUES(?)", (company,))
                member = fingerprint(provision(db, company, name, OWNER, "owners"))
                db.execute("UPDATE members SET personal_subscription=1 WHERE token_hash=?", (member,))
                db.executemany("INSERT INTO policies VALUES(?,?,?,0)",
                               [(company, role, SUBSCRIPTION) for role in CREATORS])
            else:
                require(company is None and name is None)
                user = db.execute("SELECT * FROM members WHERE token_hash=? AND active=1",
                                  (member,)).fetchone()
                require(user is not None)
                company, name = user["company"], user["name"]
            db.execute("INSERT INTO credentials VALUES(?,?,?)", (member, salt, password_hash))
            db.execute("DELETE FROM codes WHERE digest=?", (fingerprint(code),))
            log(db, company, name, "activated")
            return new_session(db, member)

    def login(self, company, name, password):
        with self.transaction() as db:
            row = db.execute(
                "SELECT c.* FROM credentials c JOIN members m ON m.token_hash=c.member "
                "WHERE m.company=? AND m.name=? AND m.active=1", (label(company), label(name))
            ).fetchone()
            digest = derive(password, row["salt"] if row else bytes(16))
            require(row is not None and secrets.compare_digest(digest, row["digest"]))
            return new_session(db, row["member"])

    def logout(self, token):
        with self.transaction() as db:
            db.execute("DELETE FROM sessions WHERE digest=?", (fingerprint(token),))

    @contextmanager
    def authenticated(self, token):
        with self.transaction() as db:
            require(isinstance(token, str) and len(token) == 43)
            user = db.execute(
                "SELECT m.* FROM sessions s JOIN members m ON s.member=m.token_hash "
                "WHERE s.digest=? AND s.expires>? AND m.active=1",
                (fingerprint(token), int(time.time()))).fetchone()
            if user is None:
                raise PermissionError("session")
            yield db, user

    def department(self, token, team):
        with self.authenticated(token) as (db, user):
            require(user["role"] in (OWNER, ADMIN))
            require(label(team).lower() != "owners")
            db.execute("INSERT INTO departments VALUES(?,?)", (user["company"], team))
            log(db, user["company"], user["name"], "department", team)

    def manage(self, token, action, name, role=None, team=None):
        with self.authenticated(token) as (db, user):
            org = user["company"]
            require(user["role"] in (OWNER, ADMIN))
            allowed = (LEAD, EMPLOYEE, REVIEWER) + ((ADMIN,) if user["role"] == OWNER else ())
            label(name)
            if action in ("add", "edit"):
                require(role in allowed)
                require(db.execute("SELECT 1 FROM departments WHERE company=? AND team=?",
                                   (org, label(team))).fetchone() is not None)
            if action == "add":
                member = fingerprint(provision(db, org, name, role, team))
            else:
                target = db.execute("SELECT * FROM members WHERE company=? AND name=? AND active=1",
                                    (org, name)).fetchone()
                require(target is not None and target["role"] in allowed)
                member = target["token_hash"]
                if action == "renew":
                    require(not db.execute("SELECT 1 FROM credentials WHERE member=?",
                                           (member,)).fetchone())
                elif action == "edit":
                    db.execute("UPDATE members SET role=?,team=? WHERE token_hash=?",
                               (role, team, member))
                elif action == "revoke":
                    db.execute("UPDATE members SET active=0 WHERE token_hash=?", (member,))
                else:
                    raise ValueError("action")
                dialogue.revoke_runs(db, org, name)
                db.execute("DELETE FROM tg_links WHERE member=?", (member,))
                db.execute("DELETE FROM sessions WHERE member=?", (member,))
                db.execute("DELETE FROM codes WHERE member=?", (member,))
            subject = f"{name} / {role} / {team}" if action in ("add", "edit") else name
            log(db, org, user["name"], action, subject)
            if action in ("add", "renew"):
                return {"code": self._code(db, member)}
            return {}

    def limits(self, token, subscription, api, cents, per_stage):
        with self.authenticated(token) as (db, user):
            require(user["role"] == OWNER)
            check_budget(subscription, api, cents, per_stage)
            org = user["company"]
            db.execute("UPDATE companies SET subscription_slots=?,api_slots=? WHERE id=?",
                       (subscription, api, org))
            db.execute("UPDATE budgets SET cents=?,per_stage=? WHERE company=?",
                       (cents, per_stage, org))
            log(db, org, user["name"], "limits", f"{subscription} / {api} / {cents} / {per_stage}")

    @staticmethod
    def _reserve(db, user, route, stages):
        plan = Teams._reserve(db, user, route, stages)
        api_count = list(plan.values()).count(API)
        if api_count:
            changed = db.execute(
                "UPDATE budgets SET cents=cents-?*per_stage WHERE company=? "
                "AND per_stage>0 AND cents>=?*per_stage", (api_count, user["company"], api_count))
            if changed.rowcount != 1:
                raise PermissionError("budget")
        return plan

    def conversation(self, token, task):
        with self.authenticated(token) as (db, user):
            result = dialogue.thread(db, user, task)
            rows = db.execute("SELECT seq,revision,actor,kind,body,created FROM dialogue WHERE task=? "
                              "ORDER BY seq DESC LIMIT 40", (task,))
            result["history"] = [dict(row) for row in rows][::-1]
            return result

    def respond(self, token, task, seq, action, text=""):
        with self.authenticated(token) as (db, user):
            dialogue.change(db, user, task, seq, action, text)

    def dashboard(self, token):
        with self.authenticated(token) as (db, user):
            org = user["company"]
            role = user["role"]
            result = {"me": {k: user[k] for k in ("company", "name", "role", "team",
                                                    "personal_subscription")}, "tasks": []}
            if role in CREATORS:
                result["reviewers"] = [r[0] for r in db.execute(
                    "SELECT name FROM members m JOIN credentials c ON m.token_hash=c.member "
                    "WHERE company=? AND role='reviewer' AND active=1 ORDER BY name", (org,))]
                result["policy"] = dict(db.execute("SELECT preferred,api_allowed FROM policies "
                                                   "WHERE company=? AND role=?", (org, role)).fetchone())
                result["left"] = MAX_TASKS - db.execute(
                    "SELECT COUNT(*) FROM tasks WHERE company=? AND author=?",
                    (org, user["name"])).fetchone()[0]
            if role in (ADMIN, OWNER):
                result["departments"] = [r[0] for r in db.execute(
                    "SELECT team FROM departments WHERE company=? ORDER BY team", (org,))]
                result["members"] = [dict(r) for r in db.execute(
                    "SELECT m.name,m.team,m.role,m.active,c.member IS NOT NULL AS enrolled "
                    "FROM members m LEFT JOIN credentials c ON m.token_hash=c.member "
                    "WHERE company=? ORDER BY m.rowid", (org,))]
            if role == OWNER:
                result["limits"] = dict(db.execute(
                    "SELECT subscription_slots,api_slots,cents,per_stage FROM companies "
                    "JOIN budgets ON id=company WHERE id=?", (org,)).fetchone())
                result["policies"] = [dict(r) for r in db.execute(
                    "SELECT role,preferred,api_allowed FROM policies WHERE company=?", (org,))]
                result["activity"] = [dict(r) for r in db.execute(
                    "SELECT actor,action,subject,created FROM activity WHERE company=? "
                    "ORDER BY seq DESC LIMIT 30", (org,))]
            where, args = self._scope(user)
            for task in db.execute(f"SELECT * FROM tasks WHERE {where} ORDER BY rowid DESC", args):
                intact = report_valid(task)
                result["tasks"].append({
                    "id": task["id"], "author": task["author"], "reviewer": task["reviewer"],
                    "created": task["created"], "sha": json.loads(task["payload"])[0],
                    "ready": intact and task["report"].startswith(f"# {READY}\n"),
                    "intact": intact,
                })
            return result
