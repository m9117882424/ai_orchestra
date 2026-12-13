"""Dedicated, opt-in Telegram transport for the local pilot. No shared notifier tokens."""
import http.client
import json
import re
import secrets
import sqlite3
import threading
import time
from dataclasses import dataclass, field

from . import dialogue
from .teams import ADMIN, OWNER, REVIEWER, Teams, fingerprint, require

SCHEMA = """
CREATE TABLE IF NOT EXISTS tg_links (
    member TEXT PRIMARY KEY REFERENCES members(token_hash),
    channel TEXT NOT NULL, lang TEXT NOT NULL, code TEXT UNIQUE, expires INTEGER NOT NULL,
    chat INTEGER, pin TEXT, attempts INTEGER NOT NULL DEFAULT 0,
    linked INTEGER NOT NULL DEFAULT 0, seen INTEGER NOT NULL DEFAULT 0,
    UNIQUE(channel,chat)
);
CREATE TABLE IF NOT EXISTS tg_receipts (
    member TEXT NOT NULL REFERENCES tg_links(member) ON DELETE CASCADE,
    message INTEGER NOT NULL, seq INTEGER NOT NULL REFERENCES dialogue(seq),
    PRIMARY KEY(member,message)
);
CREATE TABLE IF NOT EXISTS tg_offsets (
    bot INTEGER PRIMARY KEY, next INTEGER NOT NULL
);
"""
TOKEN = re.compile(r"[0-9]{6,15}:[a-zA-Z0-9_-]{20,100}")


class TransportError(Exception):
    def __init__(self, delay=5):
        self.delay = delay
        super().__init__("telegram_unavailable")


class BotAPI:
    """Fixed HTTPS destination. Never follow redirects or disclose exception URLs."""
    def __init__(self, secret):
        self._secret = secret

    def __call__(self, method, **params):
        connection = http.client.HTTPSConnection("api.telegram.org", timeout=12)
        try:
            connection.request("POST", f"/bot{self._secret}/{method}", json.dumps(params),
                               {"Content-Type": "application/json"})
            response = connection.getresponse()
            body = json.loads(response.read(2_000_000))
            if response.status == 200 and body.get("ok") is True:
                return body["result"]
            delay = body.get("parameters", {}).get("retry_after", 5)
            raise TransportError(max(5, int(delay)))
        except (OSError, http.client.HTTPException, KeyError, TypeError, ValueError, AttributeError):
            raise TransportError() from None
        finally:
            connection.close()


@dataclass
class Channel:
    api: object = field(repr=False)
    company: str
    bot: int
    username: str
    key: str = field(default_factory=lambda: secrets.token_hex(16))
    stop: threading.Event = field(default_factory=threading.Event)
    problem: bool = False


def tr(lang, ru, en):
    return ru if lang == "ru" else en


def card(view, lang):
    def t(ru, en):
        return tr(lang, ru, en)
    seq = view["seq"]
    state = view["kind"]
    intro = t("Задание", "Task") + f' #{view["task"][:8]} · v{view["revision"]}'
    status = "READY FOR HUMAN REVIEW" if view["ready"] else "BLOCKED"
    lines = [intro, f'{status} · {view["sha"]}']
    if view["brief"]:
        lines.append(t("Условия проверки", "Check instructions") + "\n" + view["brief"])
    keys = []
    if state in ("ai_question", "ai_plan", "ai_result"):
        header = {"ai_question": t("Вопрос исполнителя", "Analyst question"),
                  "ai_plan": t("План разбора", "Analysis plan"),
                  "ai_result": t("Комментарий исполнителя", "Analyst note")}[state]
        lines.append(header + " · " + view["source"] + "\n" + view["ai_text"])
    if state == "ai_question":
        lines.append(t("Ожидаем ответ автора.", "Waiting for the author."))
    elif state == "ai_result":
        lines.append(t("Вердикт остаётся в отчёте.", "Refer to the report for the verdict."))
    elif state in ("ai_stopped", "ai_expired", "ai_error", "plan_no"):
        lines.append(t("Разбор остановлен. Проверьте условия перед новым запуском.",
                       "Analysis stopped. Review the instructions before a new run."))
    elif state in ("ai_start", "answer", "plan_ok"):
        lines.append(t("Идёт разбор.", "Analysis in progress."))
    elif state == "prompt":
        lines.append(t("Что учесть при проверке?", "What should the check cover?") if view["ready"]
                     else t("Доказательства не подтверждены. Что уточнить в задании?",
                            "Evidence is missing or mismatched. What should change in the task?"))
    elif state == "ask":
        lines.append(t("Вопрос ревьюера", "Reviewer question") + "\n" + view["question"])
    elif state == "approve":
        lines.append(t("Редакция согласована. Проверка SHA не изменилась.",
                       "Revision accepted. The SHA verdict is unchanged."))
        if view["can_start"]:
            keys = [[{"text": t("Начать деморазбор", "Start demo analysis"),
                      "callback_data": f"demo:{seq}"}]]
    elif state == "return":
        lines.append(t("Нужны правки. Что изменить?", "Changes requested. What should change?"))
    elif view["expired"]:
        lines.append(t("Согласование истекло. Обновите задание.", "Expired. Revise the task."))
    elif view["can_decide"]:
        lines.append(t("Продолжить разбор по плану?", "Continue with this plan?") if state == "ai_plan"
                     else t("Согласовать только эту редакцию задания? Выпуск не выполняется.",
                       "Accept this task revision only? No release will run."))
        keys = [[{"text": t("Согласовать", "Accept"), "callback_data": f"approve:{seq}"},
                 {"text": t("На доработку", "Return"), "callback_data": f"return:{seq}"}]]
    else:
        lines.append(t("Ждём решения", "Awaiting decision") + " · " + view["approver"])
    if view["mode"] == "codex":
        lines.append(t("Ответы передаются Codex. Не вводите секреты.",
                       "Your replies go to Codex. Do not include secrets."))
    if view["mode"] and view["can_edit"]:
        keys.append([{"text": t("Остановить разбор", "Stop analysis"), "callback_data": f"stop:{seq}"}])
    lines.append(t("Ответьте на вопрос, чтобы продолжить. /set и новые условия остановят разбор.",
                   "Reply to continue. Use /set with new instructions to stop this analysis.")
                 if view["can_answer"] else t("Ответьте на сообщение, чтобы дополнить задание. /set и текст заменят его.",
                   "Reply to add instructions. Use /set followed by text to replace them.")
                 if view["can_edit"] else
                 t("Ответьте на сообщение, чтобы задать вопрос автору.", "Reply to ask the author."))
    if len("\n\n".join(lines).encode("utf-16-le")) > 8100:
        lines[2] = t("Полные условия доступны в кабинете.", "See the workspace for the full instructions.")
    return "\n\n".join(lines), keys


def send(channel, chat, text, keys=None):
    payload = {"chat_id": chat, "text": text, "protect_content": True,
               "link_preview_options": {"is_disabled": True}}
    if keys:
        payload["reply_markup"] = {"inline_keyboard": keys}
    if channel.stop.is_set():
        raise TransportError()
    return channel.api("sendMessage", **payload)["message_id"]


def linked(db, channel, chat):
    return db.execute("SELECT m.*,l.lang,l.seen FROM tg_links l JOIN members m ON m.token_hash=l.member "
                      "WHERE m.active=1 AND m.company=? AND l.channel=? AND l.chat=? AND l.linked=1",
                      (channel.company, channel.key, chat)).fetchone()


def eligible(db, user):
    # Do not broadcast every departmental task to leads.
    where, args = Teams._scope(user)
    return db.execute(f"SELECT id,payload FROM tasks WHERE {where} AND (author=? OR "
                      "(?='reviewer' AND reviewer=?)) ORDER BY rowid DESC",
                      (*args, user["name"], user["role"], user["name"])).fetchall()


def pair(db, channel, chat, raw):
    row = db.execute("SELECT member,lang FROM tg_links WHERE code=? AND channel=? AND expires>?",
                     (fingerprint(raw), channel.key, int(time.time()))).fetchone()
    if not row or db.execute("SELECT 1 FROM tg_links WHERE channel=? AND chat=? "
                             "AND (linked=1 OR expires>unixepoch())", (channel.key, chat)).fetchone():
        return
    pin = secrets.token_hex(6)
    db.execute("DELETE FROM tg_links WHERE channel=? AND linked=0 AND expires<=unixepoch()", (channel.key,))
    db.execute("UPDATE tg_links SET code=NULL,chat=?,pin=? WHERE member=?",
               (chat, fingerprint(pin), row["member"]))
    return tr(row["lang"], "Введите этот код в своём кабинете AI Orchestra. Никому его не сообщайте.",
              "Enter this code in your AI Orchestra workspace. Do not share it.") + "\n" + pin


def private(update):
    callback = update.get("callback_query")
    msg = callback["message"] if callback else update["message"]
    sender = (callback or msg)["from"]
    chat = msg["chat"]
    if (chat["type"] != "private" or type(chat["id"]) is not int or not 0 < chat["id"] < 2**63
            or type(sender["id"]) is not int or sender["id"] != chat["id"] or sender.get("is_bot") is not False
            or any(k in msg for k in ("forward_origin", "via_bot", "sender_chat", "business_connection_id"))):
        raise ValueError("private")
    return chat["id"], msg, callback


def receive(db, channel, chat, msg, callback):
    """Only trusted incoming Telegram updates reach this function. No HTTP injection endpoint."""
    text = msg.get("text", "").strip()
    if not callback and text.startswith("/start "):
        return pair(db, channel, chat, text[7:].strip())
    user = linked(db, channel, chat)
    if not user:
        return
    lang = user["lang"]
    if not callback and text == "/unlink":
        db.execute("DELETE FROM tg_links WHERE member=?", (user["token_hash"],))
        return tr(lang, "Чат отключён.", "Chat unlinked.")
    tasks = eligible(db, user)
    ids = [r["id"] for r in tasks]
    if callback and callback["data"].startswith("open:"):
        task = callback["data"][5:]
        require(task in ids)
        return dialogue.thread(db, user, task)
    menu = callback and callback["data"].startswith("tasks:")
    if menu or (not callback and text in ("/tasks", "/start", "/help")):
        if not ids:
            return tr(lang, "Заданий пока нет.", "No tasks yet.")
        start = int(callback["data"][6:]) if menu else 0
        require(0 <= start < len(tasks) and start % 10 == 0)
        keys = [[{"text": f'#{r["id"][:8]} · {json.loads(r["payload"])[0][:10]}',
                  "callback_data": "open:" + r["id"]}] for r in tasks[start:start + 10]]
        pages = [{"text": label, "callback_data": f"tasks:{index}"}
                 for label, index in (("‹", start - 10), ("›", start + 10)) if 0 <= index < len(tasks)]
        if pages:
            keys.append(pages)
        return (tr(lang, "Выберите задание. Чтобы отключить чат, введите /unlink.",
                   "Choose a task. Send /unlink to disconnect."), keys)
    ref = msg["message_id"] if callback else msg.get("reply_to_message", {}).get("message_id")
    if ref is not None:
        record = db.execute("SELECT task,d.seq FROM tg_receipts r JOIN dialogue d ON r.seq=d.seq "
                            "WHERE r.member=? AND message=?", (user["token_hash"], ref)).fetchone()
        require(record is not None and record["task"] in ids)
        task, seq = record
    elif not callback and len(ids) == 1:
        task = ids[0]
        last = db.execute("SELECT MAX(r.seq) FROM tg_receipts r JOIN dialogue d ON r.seq=d.seq "
                          "WHERE member=? AND task=?", (user["token_hash"], task)).fetchone()
        require(last[0] is not None)
        seq = last[0]
    else:
        return tr(lang, "Ответьте на карточку конкретной задачи или откройте /tasks.",
                  "Reply to a specific task card or open /tasks.")
    if callback:
        action, value = callback["data"].split(":")
        require(action in ("approve", "return", "stop", "demo") and value == str(seq))
        if action == "demo":
            view = dialogue.thread(db, user, task)
            require(view["seq"] == seq)
            dialogue.begin(db, user, view, "demo", lang)
            return
        text = ""
    elif not text.startswith("/") and dialogue.thread(db, user, task)["can_answer"]:
        action = "answer"
    elif text.casefold() in ("да", "нет", "yes", "no", "согласовать", "approve", "reject", "на доработку"):
        return tr(lang, "Для решения используйте кнопки в актуальной карточке /tasks.",
                  "Use the buttons on the current card in /tasks to decide.")
    elif user["role"] == REVIEWER:
        action = "ask"
    elif text.startswith("/set "):
        action, text = "replace", text[5:]
    elif text.startswith("/"):
        return tr(lang, "Список заданий — /tasks. Замена текста — /set и новые условия.",
                  "Open /tasks or use /set followed by new instructions.")
    else:
        action = "append"
    dialogue.change(db, user, task, seq, action, text)
    # A successful change will reach both participants through the normal delivery path.


class Telegram:
    def __init__(self, console, transport=BotAPI, background=True):
        self.console = console
        self.transport = transport
        self.background = background
        self.lock = threading.RLock()
        self.channels = {}

    def close(self):
        with self.lock:
            for channel in self.channels.values():
                channel.stop.set()
            self.channels.clear()

    def status(self, token):
        with self.lock, self.console.authenticated(token) as (db, user):
            channel = self.channels.get(user["company"])
            if not channel:
                return {"online": False}
            link = db.execute("SELECT linked FROM tg_links WHERE member=? AND channel=?",
                              (user["token_hash"], channel.key)).fetchone()
            return {"online": True, "username": channel.username,
                    "linked": bool(link and link[0]), "problem": channel.problem}

    def connect(self, token, secret):
        with self.console.authenticated(token) as (_, user):
            require(user["role"] == OWNER)
        if not isinstance(secret, str) or not TOKEN.fullmatch(secret):
            raise ValueError("telegram")
        api = self.transport(secret)
        try:
            me = api("getMe")
            if (me["is_bot"] is not True or not re.fullmatch(r"[a-zA-Z0-9_]{3,64}", me["username"])
                    or me["id"] != int(secret.split(":")[0])):
                raise ValueError("telegram")
            if api("getWebhookInfo")["url"] != "":
                raise ValueError("webhook")
        except (KeyError, TypeError, TransportError):
            raise ValueError("telegram") from None
        org = user["company"]
        with self.lock:
            if org in self.channels or any(c.bot == me["id"] for c in self.channels.values()):
                raise ValueError("bot_busy")
            channel = Channel(api, org, me["id"], me["username"])
            with self.console.authenticated(token) as (db, user):
                require(user["role"] == OWNER and user["company"] == org)
                self.clear_links(db, org)
                db.execute("INSERT OR IGNORE INTO tg_offsets VALUES(?,0)", (channel.bot,))
            self.channels[org] = channel
            if self.background:
                threading.Thread(target=self.run, args=(channel,), daemon=True).start()

    @staticmethod
    def clear_links(db, org):
        db.execute("DELETE FROM tg_links WHERE member IN (SELECT token_hash FROM members WHERE company=?)",
                   (org,))

    def disconnect(self, token):
        with self.lock, self.console.authenticated(token) as (db, user):
            require(user["role"] == OWNER)
            channel = self.channels.pop(user["company"], None)
            if channel:
                channel.stop.set()
            self.clear_links(db, user["company"])

    def code(self, token, lang):
        with self.lock, self.console.authenticated(token) as (db, user):
            channel = self.channels.get(user["company"])
            require(channel and user["role"] != ADMIN and lang in ("ru", "en"))
            member = user["token_hash"]
            db.execute("DELETE FROM tg_links WHERE member=? AND linked=0", (member,))
            raw = secrets.token_urlsafe(24)
            db.execute("INSERT INTO tg_links(member,channel,lang,code,expires) VALUES(?,?,?,?,?)",
                       (member, channel.key, lang, fingerprint(raw), int(time.time()) + 600))
            return {"command": "/start " + raw, "username": channel.username}

    def confirm(self, token, pin):
        with self.lock, self.console.authenticated(token) as (db, user):
            channel = self.channels.get(user["company"])
            require(channel and isinstance(pin, str))
            member = user["token_hash"]
            row = db.execute("SELECT pin FROM tg_links WHERE member=? AND channel=? AND linked=0 "
                             "AND expires>unixepoch() AND pin IS NOT NULL", (member, channel.key)).fetchone()
            require(row is not None)
            if secrets.compare_digest(row[0], fingerprint(pin.strip())):
                db.execute("UPDATE tg_links SET pin=NULL,linked=1,seen=COALESCE((SELECT MAX(seq) "
                           "FROM dialogue),0) WHERE member=?", (member,))
                return
            db.execute("UPDATE tg_links SET attempts=attempts+1 WHERE member=?", (member,))
            db.execute("DELETE FROM tg_links WHERE member=? AND attempts>=5", (member,))
        raise PermissionError("pin")

    def unlink(self, token):
        with self.console.authenticated(token) as (db, user):
            db.execute("DELETE FROM tg_links WHERE member=?", (user["token_hash"],))

    def deliver(self, channel, chat, view):
        # Recheck current permissions immediately before dispatch. Never send a superseded prompt.
        with self.console.transaction() as db:
            user = linked(db, channel, chat)
            if not user:
                return
            row = dialogue.thread(db, user, view["task"])
            if row["seq"] != view["seq"]:
                return
            text, keys = card(row, user["lang"])
        msg = send(channel, chat, text, keys)
        with self.console.transaction() as db:
            target = linked(db, channel, chat)
            if target and target["token_hash"] == user["token_hash"]:
                db.execute("INSERT OR IGNORE INTO tg_receipts VALUES(?,?,?)",
                           (user["token_hash"], msg, row["seq"]))

    def dispatch(self, channel, update):
        result = callback = None
        uid = update.get("update_id")
        if type(uid) is not int or not 0 <= uid < 2**63 - 1 or channel.stop.is_set():
            return
        with self.console.transaction() as db:
            if not db.execute("UPDATE tg_offsets SET next=? WHERE bot=? AND next<=?",
                              (uid + 1, channel.bot, uid)).rowcount:
                return
            try:
                chat, msg, callback = private(update)
            except (KeyError, ValueError, TypeError, AttributeError):
                return
            db.execute("SAVEPOINT inbound")
            try:
                result = receive(db, channel, chat, msg, callback)
            except (PermissionError, ValueError, LookupError, TypeError, AttributeError):
                db.execute("ROLLBACK TO inbound")
                user = linked(db, channel, chat)
                if user:
                    result = tr(user["lang"], "Ответ не принят. Откройте актуальную карточку через /tasks. "
                                "Лимит задания — 1200 знаков. Не отправляйте секреты.",
                                "Not accepted. Open the latest card with /tasks. "
                                "Limit the brief to 1,200 characters. Never send secrets.")
        if callback and callback.get("id") and not channel.stop.is_set():
            channel.api("answerCallbackQuery", callback_query_id=callback["id"])
        if isinstance(result, dict):
            self.deliver(channel, chat, result)
        elif isinstance(result, tuple):
            send(channel, chat, *result)
        elif result:
            send(channel, chat, result)

    def flush(self, channel):
        # Claim one fresh event per chat before sending. Uncertain sends are never auto-repeated.
        with self.console.transaction() as db:
            chats = [r[0] for r in db.execute("SELECT chat FROM tg_links WHERE channel=? AND linked=1",
                                             (channel.key,))]
        for chat in chats:
            with self.console.transaction() as db:
                user = linked(db, channel, chat)
                if not user:
                    continue
                row = db.execute(
                    "SELECT d.task,d.seq FROM dialogue d JOIN tasks t ON t.id=d.task "
                    "WHERE d.seq>? AND t.company=? AND ((t.author=? AND ? IN ('owner','employee','lead')) "
                    "OR (t.reviewer=? AND ?='reviewer')) AND NOT EXISTS "
                    "(SELECT 1 FROM dialogue newer WHERE newer.task=d.task AND newer.seq>d.seq) "
                    "ORDER BY d.seq LIMIT 1",
                    (user["seen"], channel.company, user["name"], user["role"],
                     user["name"], user["role"])).fetchone()
                if not row:
                    continue
                db.execute("UPDATE tg_links SET seen=? WHERE member=?", (row["seq"], user["token_hash"]))
                try:
                    view = dialogue.thread(db, user, row["task"])
                except (LookupError, ValueError):
                    continue
            self.deliver(channel, chat, view)

    def once(self, channel):
        self.flush(channel)
        with self.console.transaction() as db:
            offset = db.execute("SELECT next FROM tg_offsets WHERE bot=?", (channel.bot,)).fetchone()[0]
        updates = channel.api("getUpdates", offset=offset, timeout=3, limit=20,
                              allowed_updates=["message", "callback_query"])
        for update in updates:
            if channel.stop.is_set():
                return
            self.dispatch(channel, update)

    def run(self, channel):
        while not channel.stop.is_set():
            try:
                self.once(channel)
                channel.problem = False
            except (TransportError, sqlite3.Error, TypeError, AttributeError, LookupError,
                    OSError, ValueError, OverflowError) as exc:
                channel.problem = True
                channel.stop.wait(exc.delay if isinstance(exc, TransportError) else 5)
