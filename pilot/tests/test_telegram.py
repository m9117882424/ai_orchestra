"""No network, private credentials, or Telegram accounts are used in these tests."""
import json
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from demo.check import DATA, MANIFEST_SHA256, read_verified
from pilot.console import Console
from pilot.teams import ADMIN, EMPLOYEE, LEAD, REVIEWER
from pilot.telegram import BotAPI, Telegram, TransportError
from pilot.web import LocalServer

READY, BLOCKED = (e["sha"] for e in read_verified(DATA / "manifest.json", MANIFEST_SHA256)["examples"])


class FakeBot:
    def __init__(self):
        self.sent, self.updates, self.calls = [], [], []
        self.webhook = ""
        self.fail = False
        self.number = 100
        self.credential = str(81726354) + ":" + secrets.token_urlsafe(24)

    def __call__(self, method, **params):
        self.calls.append((method, params))
        if method == "getMe":
            return dict(id=81726354, is_bot=True, username="sample_workspace_bot")
        if method == "getWebhookInfo":
            return {"url": self.webhook}
        if method == "getUpdates":
            return [u for u in self.updates if u["update_id"] >= params["offset"]]
        if method == "answerCallbackQuery":
            return True
        if method == "sendMessage":
            self.sent.append(params)
            if self.fail:
                raise TransportError()
            return {"message_id": len(self.sent)}
        raise AssertionError(method)

    def message(self, chat, text, reply=None, press=None, **extra):
        self.number += 1
        msg = {"message_id": self.number, "chat": {"type": "private", "id": chat},
               "text": text, "from": {"id": chat, "is_bot": False}, **extra}
        if press:
            msg["message_id"] = reply
            return {"update_id": self.number, "callback_query": {
                "from": msg.pop("from"), "message": msg, "id": "123", "data": press}}
        if reply:
            msg["reply_to_message"] = {"message_id": reply}
        return {"update_id": self.number, "message": msg}

    def button(self, chat, key="approve"):
        for n in range(len(self.sent), 0, -1):
            item = self.sent[n - 1]
            if item["chat_id"] == chat and "reply_markup" in item:
                for row in item["reply_markup"]["inline_keyboard"]:
                    for b in row:
                        if b["callback_data"].startswith(key + ":"):
                            return n, b["callback_data"]
        raise AssertionError("button missing")


class Chat(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "workspace.db"
        self.s = Console(self.path)
        self.password = secrets.token_urlsafe(24)
        self.owner = self.s.enroll(self.s.setup_code(), self.password, "sample", "owner")
        self.bot = FakeBot()
        self.tg = Telegram(self.s, lambda _: self.bot, background=False)
        self.addCleanup(self.tg.close)
        self.tg.connect(self.owner, self.bot.credential)
        self.channel = self.tg.channels["sample"]

    def member(self, name, role=EMPLOYEE):
        r = self.s.manage(self.owner, "add", name, role, "general")
        return self.s.enroll(r["code"], self.password)

    def post(self, *args, **kwargs):
        update = self.bot.message(*args, **kwargs)
        self.tg.dispatch(self.channel, update)
        return update

    def link(self, token, chat, lang="ru"):
        code = self.tg.code(token, lang)["command"]
        self.post(chat, code)
        pin = self.bot.sent[-1]["text"].splitlines()[-1]
        self.tg.confirm(token, pin)
        self.assertTrue(self.tg.status(token)["linked"])
        return code, pin

    def flush(self):
        self.tg.flush(self.channel)

    def test_question_answer_edit_decision_and_replay(self):
        self.link(self.owner, 40)
        t = self.s.submit(self.owner, "one", READY)
        self.flush()
        self.assertIn("Что учесть", self.bot.sent[-1]["text"])
        self.assertIn(READY, self.bot.sent[-1]["text"])
        original = self.s.get(self.owner, t)
        update = self.post(40, "Проверить мобильный экран")
        self.tg.dispatch(self.channel, update)
        self.flush()
        no, button = self.bot.button(40)
        self.post(40, "Ещё и экспорт", no)
        self.post(40, "", no, button)
        v = self.s.conversation(self.owner, t)
        self.assertEqual(v["brief"], "Проверить мобильный экран\nЕщё и экспорт")
        self.assertEqual(v["revision"], 2)
        self.assertEqual(len(v["history"]), 3)
        self.flush()
        no, button = self.bot.button(40)
        self.post(40, "", no, button)
        self.post(40, "", no, button)
        self.assertEqual(self.s.conversation(self.owner, t)["kind"], "approve")
        self.assertEqual(len(self.s.conversation(self.owner, t)["history"]), 4)
        self.flush()
        self.post(40, "/set Только экспорт")
        view = self.s.conversation(self.owner, t)
        self.assertEqual(view["brief"], "Только экспорт")
        self.assertTrue(view["can_decide"])
        self.assertEqual(original, self.s.get(self.owner, t))
        self.assertEqual(self.s.dashboard(self.owner)["limits"]["subscription_slots"], 27)

    def test_reviewer_and_author_share_same_version_blocked_stays_blocked(self):
        reviewer = self.member("review", REVIEWER)
        self.link(self.owner, 20)
        self.link(reviewer, 21, "en")
        task = self.s.submit(self.owner, "blocked", BLOCKED, reviewer="review")
        self.flush()
        self.post(20, "Проверить SHA")
        self.flush()
        view = self.s.conversation(self.owner, task)
        self.assertFalse(view["can_decide"])
        with self.assertRaises(PermissionError):
            self.s.respond(self.owner, task, view["seq"], "approve")
        with self.assertRaises(PermissionError):
            self.s.respond(reviewer, task, view["seq"], "replace", "Change")
        no, button = self.bot.button(21)
        self.post(21, "Which branch?", no)
        self.flush()
        self.assertEqual(self.s.conversation(self.owner, task)["question"], "Which branch?")
        self.post(21, "", no, button)
        self.assertEqual(self.s.conversation(self.owner, task)["kind"], "ask")
        self.post(20, "main")
        self.flush()
        self.post(21, "", *self.bot.button(21, "return"))
        self.assertEqual(self.s.conversation(self.owner, task)["kind"], "return")
        self.flush()
        self.post(20, "/set Только main")
        self.flush()
        self.post(21, "", *self.bot.button(21))
        self.assertEqual(self.s.conversation(self.owner, task)["kind"], "approve")
        self.assertTrue(self.s.get(self.owner, task)["report"].startswith("# BLOCKED"))

    def test_no_implicit_task_with_two_active_conversations(self):
        self.link(self.owner, 30)
        one = self.s.submit(self.owner, "one", READY)
        two = self.s.submit(self.owner, "two", BLOCKED)
        self.flush()
        no = len(self.bot.sent)
        self.flush()
        self.post(30, "ambiguous")
        self.assertIn("/tasks", self.bot.sent[-1]["text"])
        self.post(30, "first only", no)
        self.assertEqual(self.s.conversation(self.owner, one)["brief"], "first only")
        self.assertFalse(self.s.conversation(self.owner, two)["brief"])
        self.post(30, "/tasks")
        self.post(30, "", *self.bot.button(30, "open"))
        self.assertIn(BLOCKED, self.bot.sent[-1]["text"])

    def test_role_change_and_revocation_invalidate_channel_access(self):
        user = self.member("target")
        self.link(user, 15)
        self.s.manage(self.owner, "edit", "target", LEAD, "general")
        user = self.s.login("sample", "target", self.password)
        self.assertFalse(self.tg.status(user)["linked"])
        self.link(user, 15)
        self.s.manage(self.owner, "revoke", "target")
        count = len(self.bot.sent)
        self.post(15, "/tasks")
        self.assertEqual(count, len(self.bot.sent))

    def test_untrusted_chats_cannot_bind_or_answer(self):
        code = self.tg.code(self.owner, "ru")["command"]
        for changes in ({"chat": {"type": "supergroup", "id": 1}},
                        {"from": {"id": 2, "is_bot": False}},
                        {"from": {"id": 1, "is_bot": True}}, {"forward_origin": {}}):
            update = self.bot.message(1, code)
            update["message"].update(changes)
            self.tg.dispatch(self.channel, update)
        self.assertFalse(self.bot.sent)
        self.post(1, code)
        self.post(2, code)
        self.post(1, "/tasks")
        self.assertEqual(len(self.bot.sent), 1)
        for _ in range(5):
            with self.assertRaises(PermissionError):
                self.tg.confirm(self.owner, "no")
        with self.assertRaises(PermissionError):
            self.tg.confirm(self.owner, self.bot.sent[-1]["text"].splitlines()[-1])
        self.assertFalse(self.tg.status(self.owner)["linked"])

    def test_secret_and_codes_absent_in_disk_and_dashboard(self):
        code, pin = self.link(self.owner, 7)
        task = self.s.submit(self.owner, "test", READY)
        self.flush()
        self.post(7, "token " + self.bot.credential)
        self.assertFalse(self.s.conversation(self.owner, task)["brief"])
        raw = self.path.read_bytes() + json.dumps([self.s.dashboard(self.owner),
                                                   self.tg.status(self.owner)]).encode()
        for value in (code.split()[1], pin, self.bot.credential):
            self.assertNotIn(value.encode(), raw)
        self.post(7, "/unlink")
        self.assertFalse(self.tg.status(self.owner)["linked"])

    def test_only_owner_can_connect_no_active_webhook(self):
        admin = self.member("admin", ADMIN)
        self.tg.disconnect(self.owner)
        self.assertFalse(self.tg.status(admin)["online"])
        for secret in ("bad", "https://other.invalid/", self.bot.credential + "\n"):
            with self.assertRaises(ValueError):
                self.tg.connect(self.owner, secret)
        count = len(self.bot.calls)
        with self.assertRaises(PermissionError):
            self.tg.connect(admin, self.bot.credential)
        with self.assertRaises(PermissionError):
            self.tg.disconnect(admin)
        self.assertEqual(count, len(self.bot.calls))
        self.bot.webhook = "https://example.invalid"
        with self.assertRaisesRegex(ValueError, "webhook"):
            self.tg.connect(self.owner, self.bot.credential)
        self.assertNotIn("deleteWebhook", [m for m, _ in self.bot.calls])

    def test_separate_companies_and_guessing_foreign_task(self):
        other = self.s.enroll(self.s.setup_code(True), self.password, "second", "owner")
        foreign = self.s.submit(other, "other", READY)
        self.assertFalse(self.tg.status(other)["online"])
        with self.assertRaisesRegex(ValueError, "bot_busy"):
            self.tg.connect(other, self.bot.credential)
        self.link(self.owner, 80)
        self.post(80, "", 1, "open:" + foreign)
        self.assertNotIn(READY, self.bot.sent[-1]["text"])
        with self.assertRaises(LookupError):
            self.s.conversation(self.owner, foreign)

    def test_wrong_recipient_cannot_approve_or_hit_anothers_card(self):
        other = self.member("peer")
        self.link(self.owner, 11)
        self.link(other, 12)
        t = self.s.submit(self.owner, "first", READY)
        self.flush()
        self.post(11, "instructions")
        self.flush()
        no, action = self.bot.button(11)
        self.post(12, "", no, action)
        self.post(12, "other", no)
        self.assertNotIn(READY, self.bot.sent[-1]["text"])
        self.assertEqual(self.s.conversation(self.owner, t)["kind"], "append")

    def test_text_is_not_approval_and_length_is_bounded(self):
        self.link(self.owner, 41)
        task = self.s.submit(self.owner, "one", READY)
        self.flush()
        self.post(41, "Verify")
        self.flush()
        self.post(41, "да")
        self.post(41, "x"*1200)
        view = self.s.conversation(self.owner, task)
        self.assertEqual(view["kind"], "append")
        self.assertEqual(view["brief"], "Verify")
        self.assertTrue(view["can_decide"])

    def test_reviewer_can_page_through_assigned_tasks(self):
        reviewer = self.member("review", REVIEWER)
        self.link(reviewer, 61)
        user = self.member("author")
        self.s.simulate_subscription(user, True)
        self.s.set_limits(self.owner, 36)
        first = self.s.submit(user, "one", READY, reviewer="review")
        for n in range(10):
            self.s.submit(self.owner, str(n), BLOCKED, reviewer="review")
        self.post(61, "/tasks")
        self.post(61, "", *self.bot.button(61, "tasks"))
        self.assertEqual(self.bot.button(61, "open")[1], "open:" + first)

    def test_pending_expiry_or_invalid_evidence_blocks_approval(self):
        task = self.s.submit(self.owner, "one", READY)
        self.s.respond(self.owner, task, self.s.conversation(self.owner, task)["seq"], "append", "check")
        seq = self.s.conversation(self.owner, task)["seq"]
        with self.s.transaction() as db:
            db.execute("UPDATE dialogue SET created=0 WHERE seq=?", (seq,))
        with self.assertRaises(PermissionError):
            self.s.respond(self.owner, task, seq, "approve")
        with patch("pilot.teams.DATA", self.path.parent / "none"):
            with self.assertRaisesRegex(ValueError, "integrity"):
                self.s.respond(self.owner, task, seq, "approve")
        with self.s.transaction() as db:
            db.execute("UPDATE tasks SET payload=replace(payload,?,?) WHERE id=?", (READY, BLOCKED, task))
        with self.assertRaisesRegex(ValueError, "integrity"):
            self.s.conversation(self.owner, task)

    def test_disconnect_and_restart_require_pairing_again(self):
        self.link(self.owner, 49)
        task = self.s.submit(self.owner, "abc", READY)
        self.flush()
        update = self.post(49, "Save history")
        self.tg.disconnect(self.owner)
        self.tg.connect(self.owner, self.bot.credential)
        self.assertFalse(self.tg.status(self.owner)["linked"])
        self.tg.close()
        local = Console(self.path)
        off = Telegram(local)
        self.assertFalse(off.status(self.owner)["online"])
        self.assertEqual(local.conversation(self.owner, task)["brief"], "Save history")
        with local.transaction() as db:
            self.assertEqual(db.execute("SELECT next FROM tg_offsets").fetchone()[0],
                             update["update_id"] + 1)

    def test_lost_ack_not_repeated_and_manual_recovery(self):
        self.link(self.owner, 60)
        self.s.submit(self.owner, "a", READY)
        self.bot.fail = True
        with self.assertRaises(TransportError):
            self.flush()
        sent = len(self.bot.sent)
        self.bot.fail = False
        self.flush()
        self.assertEqual(sent, len(self.bot.sent))
        self.post(60, "/tasks")
        self.post(60, "", *self.bot.button(60, "open"))
        self.assertIn(READY, self.bot.sent[-1]["text"])

    def test_polling_and_offset_after_duplicate(self):
        self.link(self.owner, 90)
        task = self.s.submit(self.owner, "poll", READY)
        self.bot.updates.append(self.bot.message(90, "check layout"))
        self.tg.once(self.channel)
        self.tg.once(self.channel)
        self.assertEqual(self.s.conversation(self.owner, task)["revision"], 1)
        self.assertEqual(self.bot.calls[-1][1]["offset"], self.bot.number+1)

    def test_transport_fixed_target_and_redacted_error(self):
        with patch("pilot.telegram.http.client.HTTPSConnection") as conn:
            conn.return_value.request.side_effect = OSError(self.bot.credential)
            with self.assertRaises(TransportError) as raised:
                BotAPI(self.bot.credential)("getMe")
            conn.assert_called_once_with("api.telegram.org", timeout=12)
            self.assertNotIn(self.bot.credential, str(raised.exception))
            self.assertTrue(conn.return_value.close.called)

    def test_expired_pairing_code_and_partial_updates(self):
        code = self.tg.code(self.owner, "en")["command"]
        with self.s.transaction() as db:
            db.execute("UPDATE tg_links SET expires=0")
        self.post(7, code)
        self.tg.dispatch(self.channel, {"update_id": 9999, "edited_message": {}})
        self.assertFalse(self.bot.sent)

    def test_http_has_no_update_injection_route(self):
        import http.client
        import threading
        with LocalServer(self.path) as server:
            server.telegram.close()
            server.telegram = self.tg
            threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
            try:
                def post(path, body, session):
                    conn = http.client.HTTPConnection(server.host, timeout=5)
                    try:
                        conn.request("POST", "/api/" + path, json.dumps(body), {
                            "Content-Type": "application/json", "Origin": server.origin,
                            "X-Orchestra": "local", "Cookie": server.cookie_name + "=" + session})
                        response = conn.getresponse()
                        return response.status, response.read()
                    finally:
                        conn.close()
                self.assertEqual(post("telegram/updates", {"update_id": 10}, self.owner)[0], 404)
                self.assertEqual(post("telegram/disconnect", {}, self.owner)[0], 200)
                payload = {"secret": self.bot.credential}
                self.assertEqual(post("telegram/connect", payload, "")[0], 401)
                self.assertEqual(post("telegram/connect", payload, self.owner), (200, b"{}"))
                self.assertEqual(post("telegram/code", {"lang":"en"}, self.owner)[0], 200)
                task = self.s.submit(self.owner, "a", READY)
                body = {"task":task, "seq":self.s.conversation(self.owner, task)["seq"],
                        "action":"append", "text":"scope"}
                self.assertEqual(post("dialogue", body, self.owner)[0], 200)
                self.assertEqual(post("dialogue", body, self.owner)[0], 409)
            finally:
                server.shutdown()
