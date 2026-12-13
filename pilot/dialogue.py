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
CREATE TABLE IF NOT EXISTS pilot_runs (
    task TEXT PRIMARY KEY REFERENCES tasks(id),
    first_seq INTEGER NOT NULL REFERENCES dialogue(seq), seq INTEGER NOT NULL REFERENCES dialogue(seq),
    mode TEXT NOT NULL CHECK(mode IN ('demo','codex')), lang TEXT NOT NULL,
    turns INTEGER NOT NULL DEFAULT 0, claimed INTEGER NOT NULL DEFAULT 0,
    expires INTEGER NOT NULL, owner_key TEXT NOT NULL REFERENCES members(token_hash)
);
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
    pending = event["kind"] in ("append", "replace", "ai_plan")
    run = db.execute("SELECT * FROM pilot_runs WHERE task=? AND seq=?",
                     (task_id, event["seq"])).fetchone()
    expired = pending and event["created"] + TTL <= time.time()
    if run and run["expires"] <= time.time():
        expired = True
    brief = db.execute("SELECT body FROM dialogue WHERE task=? AND kind IN ('append','replace') "
                       "ORDER BY seq DESC LIMIT 1", (task_id,)).fetchone()
    source = db.execute("SELECT body FROM dialogue WHERE task=? AND kind='ai_start' "
                        "ORDER BY seq DESC LIMIT 1", (task_id,)).fetchone()
    return {"source": source[0] if source else None, "task": task_id, "sha": json.loads(task["payload"])[0],
            "ready": task["report"].startswith(f"# {READY}\n"),
            "author": task["author"], "approver": task["reviewer"] or task["author"],
            "revision": event["revision"], "seq": event["seq"], "kind": event["kind"],
            "brief": brief[0] if brief else "", "question": event["body"] if event["kind"] == "ask" else "",
            "can_edit": author, "can_ask": reviewer, "can_decide": decision and pending and not expired,
            "can_start": author and event["kind"] == "approve" and event["created"] + TTL > time.time(),
            "mode": run["mode"] if run else None,
            "turns": run["turns"] if run else 0,
            "ai_text": event["body"] if event["kind"].startswith("ai_") else "",
            "can_answer": bool(run and author and event["kind"] == "ai_question" and not expired),
            "expired": expired}


def record(db, task, revision, actor, kind, body=""):
    return db.execute("INSERT INTO dialogue(task,revision,actor,kind,body,digest,payload) "
                      "SELECT id,?,?,?,?,digest,payload FROM tasks WHERE id=?",
                      (revision, actor, kind, body, task)).lastrowid


def begin(db, user, view, mode, lang):
    """The caller must authorize the selected transport before creating a run."""
    require(view["can_start"] and lang in ("ru", "en") and mode in ("demo", "codex"))
    task = view["task"]
    first = record(db, task, view["revision"], user["name"], "ai_start", mode)
    db.execute("INSERT INTO pilot_runs(task,first_seq,seq,mode,lang,expires,owner_key) "
               "VALUES(?,?,?,?,?,?,?)", (task, first, first, mode, lang,
                                          int(time.time()) + TTL, user["token_hash"]))


def interrupt(db, task, kind="ai_stopped"):
    row = db.execute("SELECT d.revision,d.seq FROM dialogue d JOIN pilot_runs r ON d.seq=r.seq "
                     "WHERE r.task=? AND d.seq=(SELECT MAX(seq) FROM dialogue WHERE task=?)",
                     (task, task)).fetchone()
    db.execute("DELETE FROM pilot_runs WHERE task=?", (task,))
    if row:
        record(db, task, row["revision"], None, kind)


def revoke_runs(db, company, name):
    rows = db.execute("SELECT r.task FROM pilot_runs r JOIN tasks t ON t.id=r.task "
                      "WHERE t.company=? AND (t.author=? OR t.reviewer=?)", (company, name, name)).fetchall()
    for row in rows:
        interrupt(db, row["task"])


def change(db, user, task, seq, action, text=""):
    """Compare and append in the caller's IMMEDIATE transaction. No execution privileges."""
    view = thread(db, user, task)
    if type(seq) is not int or view["seq"] != seq:
        raise ValueError("stale")
    revision = view["revision"]
    if action == "stop":
        require(view["mode"] and view["can_edit"])
        interrupt(db, task)
        return
    if action in ("append", "replace", "ask", "answer"):
        if action == "answer":
            require(view["can_answer"])
        require(view["can_ask"] if action == "ask" else view["can_edit"])
        if not isinstance(text, str) or not text.strip() or SECRET.search(text):
            raise ValueError("brief")
        text = text.strip()
        if action == "append" and view["brief"]:
            text = view["brief"] + "\n" + text
        if len(text) > MAX_BRIEF or any(ord(c) < 32 and c != "\n" for c in text):
            raise ValueError("brief")
        if action in ("append", "replace"):
            revision += 1
    elif action in ("approve", "return"):
        require(view["can_decide"] and text == "")
        if view["kind"] == "ai_plan":
            require(view["mode"])
            action = "plan_ok" if action == "approve" else "plan_no"
    else:
        raise ValueError("action")
    if action in ("answer", "plan_ok"):
        new_seq = record(db, task, revision, user["name"], action, text)
        require(db.execute("UPDATE pilot_runs SET seq=?,claimed=0 WHERE task=? AND seq=? "
                           "AND expires>unixepoch()", (new_seq, task, seq)).rowcount == 1)
    else:
        if view["mode"]:
            if action == "plan_no":
                db.execute("DELETE FROM pilot_runs WHERE task=?", (task,))
            else:
                interrupt(db, task)
        record(db, task, revision, user["name"], action, text)
