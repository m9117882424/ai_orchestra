"""Exercise the whole continuation flow with a test transport and a fake CLI."""
import json
import os
import secrets
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from demo.check import DATA, MANIFEST_SHA256, read_verified
from pilot.console import Console
from pilot.executor import Executor, codex_turn, validate
from pilot.teams import ADMIN, API, EMPLOYEE, OWNER, REVIEWER
from pilot.telegram import Telegram
from pilot.tests.test_telegram import FakeBot

READY, BLOCKED = [e["sha"] for e in read_verified(DATA / "manifest.json", MANIFEST_SHA256)["examples"]]


class Execution(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "db"
        self.console = Console(self.path)
        self.password = secrets.token_urlsafe(24)
        self.author = self.console.enroll(self.console.setup_code(), self.password, "north", "alex")
        self.worker = Executor(self.console)

    def member(self, name, role):
        invite = self.console.manage(self.author, "add", name, role, "general")
        return self.console.enroll(invite["code"], self.password)

    def state(self, token=None):
        return self.console.conversation(token or self.author, self.task)

    def reply(self, action, text="", token=None):
        actor = token or self.author
        self.console.respond(actor, self.task, self.state(actor)["seq"], action, text)

    def approved(self, sha=READY, reviewer=None, **kwargs):
        self.task = self.console.submit(self.author, "release", sha,
                                        reviewer="sam" if reviewer else None, **kwargs)
        self.reply("append", "Check regression coverage")
        self.reply("approve", token=reviewer)

    def start(self, mode="demo"):
        self.worker.start(self.author, self.task, self.state()["seq"], mode, "en")

    def bind(self):
        with patch("pilot.executor.os.geteuid", return_value=10001, create=True), \
                patch("pilot.executor.os.name", "posix"):
            self.worker = Executor(self.console, ("north", "alex"))

    def test_question_restart_reply_review_and_result_same_task(self):
        self.approved(BLOCKED)
        old = self.console.get(self.author, self.task)
        self.start()
        self.assertTrue(self.worker.once())
        self.assertFalse(self.worker.once())
        self.assertEqual(self.state()["kind"], "ai_question")
        self.assertTrue(self.state()["can_answer"])
        self.console = Console(self.path)
        self.worker = Executor(self.console)
        self.reply("answer", "review")
        self.worker.once()
        self.assertIn("review", self.state()["ai_text"])
        self.assertEqual(self.state()["kind"], "ai_plan")
        self.assertFalse(self.worker.once())
        self.reply("approve")
        self.worker.once()
        self.assertEqual(self.state()["kind"], "ai_result")
        self.assertIn("review", self.state()["ai_text"])
        self.assertIn("regression", self.state()["ai_text"])
        self.assertEqual(self.state()["revision"], 1)
        self.assertFalse(self.state()["ready"])
        self.assertEqual(old, self.console.get(self.author, self.task))
        self.assertEqual(self.console.tasks(self.author), [self.task])
        self.assertEqual(self.console.dashboard(self.author)["limits"]["subscription_slots"], 27)
        self.assertFalse(self.worker.once())

    def test_author_answers_only_reviewer_decides(self):
        reviewer = self.member("sam", REVIEWER)
        self.approved(reviewer=reviewer)
        with self.assertRaises(PermissionError):
            self.worker.start(reviewer, self.task, self.state()["seq"], "demo", "en")
        self.start()
        self.worker.once()
        with self.assertRaises(PermissionError):
            self.reply("answer", "no", token=reviewer)
        self.reply("answer", "tests")
        self.worker.once()
        with self.assertRaises(PermissionError):
            self.reply("approve")
        self.reply("return", token=reviewer)
        self.assertFalse(self.worker.once())
        self.assertEqual(self.state()["kind"], "plan_no")

    def test_no_cross_user_or_cross_tenant_launch(self):
        self.approved()
        for who in (self.member("other", EMPLOYEE), self.member("admin", ADMIN),
                    self.console.enroll(self.console.setup_code(True), self.password, "south", "alex")):
            with self.assertRaises(LookupError):
                self.worker.start(who, self.task, self.state()["seq"], "demo", "en")

    def test_edit_during_processing_discards_late_result(self):
        self.approved()
        self.start()
        def interrupt(context):
            self.reply("replace", "Different criteria")
            return {"kind":"result","text":"stale result"}
        with patch("pilot.executor.demo_turn", side_effect=interrupt):
            self.worker.once()
        self.assertEqual(self.state()["kind"], "replace")
        self.assertEqual(self.state()["revision"], 2)
        self.assertNotIn("stale result", json.dumps(self.state()))
        self.assertFalse(self.worker.once())
        with self.assertRaises(PermissionError):
            self.start()

    def test_concurrent_workers_only_one_turn(self):
        self.approved()
        self.start()
        started, release = threading.Event(), threading.Event()
        def hold(context):
            started.set()
            release.wait(5)
            return {"kind":"question","text":"focus?"}
        with patch("pilot.executor.demo_turn", side_effect=hold) as invoke:
            worker = threading.Thread(target=self.worker.once)
            worker.start()
            try:
                self.assertTrue(started.wait(5))
                self.assertFalse(Executor(self.console).once())
            finally:
                release.set()
                worker.join()
            self.assertEqual(invoke.call_count, 1)
        self.assertEqual(self.state()["kind"], "ai_question")

    def test_revocation_during_invocation_stops_publication(self):
        reviewer = self.member("sam", REVIEWER)
        self.approved(reviewer=reviewer)
        self.start()
        def revoke(context):
            self.console.manage(self.author, "revoke", "sam")
            return {"kind":"result","text":"discard me"}
        with patch("pilot.executor.demo_turn", side_effect=revoke):
            self.worker.once()
        self.assertEqual(self.state()["kind"], "ai_stopped")
        self.assertNotIn("discard me", json.dumps(self.state()))

    def test_duplicate_submit_stale_answer_and_stop(self):
        self.approved()
        old = self.state()["seq"]
        self.start()
        with self.assertRaisesRegex(ValueError, "stale"):
            self.worker.start(self.author, self.task, old, "demo", "en")
        self.worker.once()
        old = self.state()["seq"]
        self.reply("answer", "tests")
        with self.assertRaisesRegex(ValueError, "stale"):
            self.console.respond(self.author, self.task, old, "answer", "different")
        self.reply("stop")
        self.assertEqual(self.state()["kind"], "ai_stopped")
        self.assertFalse(self.worker.once())

    def test_model_cannot_supply_privileged_actions(self):
        for action in ["ai_result", "plan_ok", "deploy", "merge", "approve", "run", "answer"]:
            with self.assertRaises(ValueError):
                validate({"kind":action, "text":"x"}, 1)
        for body in ("", "x"*901, "sk-"+"a"*20, "test\0", None):
            with self.assertRaises(ValueError):
                validate({"kind":"result", "text":body}, 1)
        with self.assertRaises(ValueError):
            validate({"kind":"plan", "text":"x", "command":"write"}, 1)
        self.approved()
        with self.assertRaises(ValueError):
            self.reply("ai_question", "forged")

    def test_no_default_codex_no_api_and_no_silent_substitution(self):
        self.approved()
        for mode in ("codex", "api", "opencode"):
            with self.assertRaises(PermissionError):
                self.start(mode)
        self.bind()
        self.console.simulate_subscription(self.author, False)
        with self.assertRaises(PermissionError):
            self.start("codex")
        self.assertFalse(self.worker.once())

    def test_api_bound_reviewer_cannot_run_as_codex(self):
        self.bind()
        self.console.limits(self.author, 30, 5, 100, 5)
        self.console.set_policy(self.author, OWNER, allow_api=True)
        self.approved(stages={"reviewer":API})
        with self.assertRaises(PermissionError):
            self.start("codex")
        self.assertFalse(self.worker.once())

    def test_codex_failure_never_falls_back_or_discloses_exception(self):
        self.bind()
        self.approved()
        self.start("codex")
        with patch("pilot.executor.codex_turn", side_effect=RuntimeError("private")) as invoke, \
                patch("pilot.executor.demo_turn") as demo:
            self.worker.once()
            self.assertFalse(self.worker.once())
            invoke.assert_called_once()
            demo.assert_not_called()
        self.assertEqual(self.state()["kind"], "ai_error")
        self.assertNotIn("private", json.dumps(self.state()))

    def test_context_and_three_turn_bound(self):
        self.bind()
        self.approved()
        self.start("codex")
        with patch("pilot.executor.codex_turn", return_value={"kind":"question", "text":"What?"}) as engine:
            for answer in ("login", "mobile"):
                self.worker.once()
                self.reply("answer", answer)
            self.worker.once()
            self.assertFalse(self.worker.once())
            self.assertEqual(engine.call_count, 3)
            prompt = engine.call_args.args[0]
            self.assertEqual(prompt["turn"], 3)
            self.assertEqual(prompt["sha"], READY)
            self.assertEqual([m["body"] for m in prompt["history"] if m["kind"]=="answer"],
                             ["login", "mobile"])
            self.assertNotIn("alex", json.dumps(prompt))
            self.assertNotIn(self.author, json.dumps(prompt))
        self.assertEqual(self.state()["kind"], "ai_error")

    def test_changed_evidence_blocks_continuation(self):
        self.approved()
        self.start()
        with patch("pilot.teams.DATA", self.path.parent / "missing"), patch("pilot.executor.demo_turn") as invoke:
            self.worker.once()
            invoke.assert_not_called()
        self.assertEqual(self.state()["kind"], "ai_error")

    def test_live_restart_does_not_repeat_a_call(self):
        self.bind()
        self.approved()
        self.start("codex")
        other = Executor(self.console)
        with patch("pilot.executor.codex_turn") as engine:
            other.launch()
            other.close()
            engine.assert_not_called()
        self.assertEqual(self.state()["kind"], "ai_stopped")

    def test_revoking_personal_subscription_stops_next_turn(self):
        self.bind()
        self.approved()
        self.start("codex")
        with patch("pilot.executor.codex_turn", return_value={"kind":"question","text":"Focus?"}) as call:
            self.worker.once()
            self.console.simulate_subscription(self.author, False)
            self.reply("answer", "tests")
            self.worker.once()
            call.assert_called_once()
        self.assertEqual(self.state()["kind"], "ai_error")

    def test_unbound_member_cannot_use_other_subscription(self):
        self.bind()
        user = self.member("user", EMPLOYEE)
        self.console.simulate_subscription(user, True)
        self.task = self.console.submit(user, "release", READY)
        self.reply("append", "review", token=user)
        self.reply("approve", token=user)
        self.assertFalse(self.worker.conversation(user, self.task)["codex_allowed"])
        with self.assertRaises(PermissionError):
            self.worker.start(user, self.task, self.state(user)["seq"], "codex", "en")

    def test_expiry_blocks_pending_question(self):
        self.approved()
        self.start()
        self.worker.once()
        with self.console.transaction() as db:
            db.execute("UPDATE pilot_runs SET expires=0")
        with self.assertRaises(PermissionError):
            self.reply("answer", "too late")
        self.worker.once()
        self.assertEqual(self.state()["kind"], "ai_expired")

    def test_telegram_q_and_a_and_confirm_plan(self):
        bot = FakeBot()
        tg = Telegram(self.console, lambda _: bot, background=False)
        self.addCleanup(tg.close)
        tg.connect(self.author, bot.credential)
        ch = tg.channels["north"]
        command = tg.code(self.author, "en")["command"]
        tg.dispatch(ch, bot.message(42, command))
        tg.confirm(self.author, bot.sent[-1]["text"].splitlines()[-1])
        self.approved()
        tg.flush(ch)
        num, btn = bot.button(42, "demo")
        tg.dispatch(ch, bot.message(42, "", num, "codex:" + btn.split(":")[1]))
        self.assertFalse(self.worker.once())
        tg.dispatch(ch, bot.message(42, "", num, btn))
        self.worker.once()
        tg.flush(ch)
        self.assertIn("Analyst question", bot.sent[-1]["text"])
        message = bot.message(42, "tests", len(bot.sent))
        tg.dispatch(ch, message)
        tg.dispatch(ch, message)
        self.worker.once()
        tg.flush(ch)
        self.assertIn("Analysis plan", bot.sent[-1]["text"])
        tg.dispatch(ch, bot.message(42, "", *bot.button(42)))
        self.worker.once()
        tg.flush(ch)
        self.assertIn("Analyst note", bot.sent[-1]["text"])
        self.assertIn("tests", bot.sent[-1]["text"])
        self.assertEqual(self.state()["kind"], "ai_result")

    @unittest.skipUnless(os.name == "posix", "POSIX subscription lane")
    def test_codex_cli_contract_with_synthetic_executable(self):
        folder = self.path.parent
        binary = folder / "codex"
        binary.write_text(f"#!{sys.executable}\n" + """
import json,os,pathlib,sys
args=sys.argv
if args[1:3]==['login','status']:
    print('Logged in using ChatGPT')
    sys.exit(0)
assert not os.environ.get('UNRELATED_SECRET')
assert args[1]=='exec' and args[-1]=='-'
assert args[args.index('--sandbox')+1]=='read-only'
assert args[args.index('--disable')+1]=='shell_tool'
assert 'forced_login_method=chatgpt' in args and '--ignore-user-config' in args
assert not list(pathlib.Path(args[args.index('--cd')+1]).iterdir())
assert json.loads(pathlib.Path(args[args.index('--output-schema')+1]).read_text())['additionalProperties'] is False
assert 'What to inspect?' in sys.stdin.read()
pathlib.Path(args[args.index('--output-last-message')+1]).write_text(json.dumps(dict(kind='question',text='Which check?')))
print(json.dumps(dict(type='turn.completed')))
""")
        binary.chmod(0o700)
        env = {"HOME":str(folder),"PATH":str(folder),"UNRELATED_SECRET":"synthetic"}
        with patch.dict(os.environ, env, clear=True), patch("os.geteuid", return_value=10001):
            self.assertEqual(codex_turn({"brief":"What to inspect?"})["text"], "Which check?")
            with patch.dict(os.environ, {"OPENAI_API_KEY":"disabled"}), self.assertRaises(RuntimeError):
                codex_turn({})
            binary.write_text(binary.read_text().replace("using ChatGPT", "using API key"))
            with self.assertRaises(RuntimeError):
                codex_turn({})
