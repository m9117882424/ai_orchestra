"""Versioned instructions alongside a verified, immutable pilot task."""
import json
import re
import time

from demo.check import READY
from .teams import CREATORS, REVIEWER, Teams, report_valid, require

TTL = 24 * 3600
MAX_BRIEF = 1200
SECRET = re.compile(r"\d{6,15}:[\w-]{20,}|sk-[\w-]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY")

SCHEMA = """
CREATE TABLE IF NOT EXISTS dialogue (
    seq INTEGER PRIMARY KEY, task TEXT NOT NULL REFERENCES tasks(id),
    revision INTEGER NOT NULL, actor TEXT, kind TEXT NOT NULL,
    body TEXT NOT NULL, created INTEGER NOT NULL DEFAULT (unixepoch()),
    digest TEXT NOT NULL, payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS dialogue_task ON dialogue(task,seq);
CREATE TRIGGER IF NOT EXISTS ask_on_check AFTER INSERT ON tasks BEGIN
    INSERT INTO dialogue(task,revision,kind,body,digest,payload)
    VALUES(NEW.id,0,'prompt','',NEW.digest,NEW.payload);
END;
INSERT INTO dialogue(task,revision,kind,body,digest,payload)
    SELECT id,0,'prompt','',digest,payload FROM tasks
    WHERE NOT EXISTS (SELECT 1 FROM dialogue WHERE task=tasks.id);
"""


def thread(db, user, task_id):
    where, args = Teams._scope(user)
    task = db.execute(f"SELECT * FROM tasks WHERE {where} AND id=?", (*args, task_id)).fetchone()
    if task is None:
        raise LookupError("Task unavailable")
    event = db.execute("SELECT * FROM dialogue WHERE task=? ORDER BY seq DESC LIMIT 1",
                       (task_id,)).fetchone()
    if (not event or task["digest"] != event["digest"] or task["payload"] != event["payload"]
            or not report_valid(task)):
        raise ValueError("Report integrity check failed")
    author = user["name"] == task["author"] and user["role"] in CREATORS
    reviewer = user["role"] == REVIEWER and user["name"] == task["reviewer"]
    decision = reviewer if task["reviewer"] else author
    pending = event["kind"] in ("append", "replace")
    expired = pending and event["created"] + TTL <= time.time()
    brief = db.execute("SELECT body FROM dialogue WHERE task=? AND kind IN ('append','replace') "
                       "ORDER BY seq DESC LIMIT 1", (task_id,)).fetchone()
    return {"task": task_id, "sha": json.loads(task["payload"])[0],
            "ready": task["report"].startswith(f"# {READY}\n"),
            "author": task["author"], "approver": task["reviewer"] or task["author"],
            "revision": event["revision"], "seq": event["seq"], "kind": event["kind"],
            "brief": brief[0] if brief else "", "question": event["body"] if event["kind"] == "ask" else "",
            "can_edit": author, "can_ask": reviewer, "can_decide": decision and pending and not expired,
            "expired": expired}


def change(db, user, task, seq, action, text=""):
    """Compare and append in the caller's IMMEDIATE transaction. No execution privileges."""
    view = thread(db, user, task)
    if type(seq) is not int or view["seq"] != seq:
        raise ValueError("stale")
    revision = view["revision"]
    if action in ("append", "replace", "ask"):
        require(view["can_ask"] if action == "ask" else view["can_edit"])
        if not isinstance(text, str) or not text.strip() or SECRET.search(text):
            raise ValueError("brief")
        text = text.strip()
        if action == "append" and view["brief"]:
            text = view["brief"] + "\n" + text
        if len(text) > MAX_BRIEF or any(ord(c) < 32 and c != "\n" for c in text):
            raise ValueError("brief")
        if action != "ask":
            revision += 1
    elif action in ("approve", "return"):
        require(view["can_decide"] and text == "")
    else:
        raise ValueError("action")
    db.execute("INSERT INTO dialogue(task,revision,actor,kind,body,digest,payload) "
               "SELECT id,?,?,?,?,digest,payload FROM tasks WHERE id=?",
               (revision, user["name"], action, text, task))
