# Interactive task analysis

[Русский](executor.ru.md) · **English** · [Workspace](workspace.en.md) · [Telegram](telegram.en.md)

## First run without a model

1. Start Python 3.12 with `python3 -m pilot.web`. On Windows use `py -3.12 -m pilot.web`. Run example 2 under Check a SHA and select Discuss task.
2. Send “Explain why this release is blocked despite passing tests”. Accept the instructions. An assigned reviewer must do this when present.
3. As the author, choose Start demo analysis in the workspace or the paired private Telegram chat. The analyst asks a question in the same task. Answer “Focus on the review”.
4. Accept the proposed plan or request changes. The assigned reviewer decides. Without an assigned reviewer the author decides. Typing “yes” or “no” cannot approve a plan.
5. Once accepted, the plan produces a comment in the chat. Open the report and verify **BLOCKED** is unchanged. A reply preserves the instruction revision, task ID and stage reservation.

The demo asks a predefined question. In optional Codex mode the model chooses a clarification, an analysis plan for approval or a final comment. Both modes cover the synthetic report only. They do not inspect a working repository, edit project files, release software or authorize payments.

## Continue or stop

| Situation | Action |
| --- | --- |
| The analyst asks a question | The author sends a plain text answer. For multiple tasks in Telegram, reply to the current card. Waiting holds no model process. |
| Instructions changed | Select Replace instructions or send `/set` with new text. This stops the current analysis. Accept the new revision and start separately. |
| Stop the analysis | As the author, choose Stop analysis. An in-flight call can still finish and consume subscription allowance. Its result will be discarded. |
| Missing card | Send `/tasks` or open the workspace. Uncertain deliveries are never retried automatically. |
| Expiry or incomplete response | Revise the instructions and get them accepted again. No automatic retries or provider fallback follow a failure. |

Each analysis has a three-turn limit and a 24-hour deadline starting at launch. Access, revision, SHA and report integrity are checked each turn. Pending demo questions survive a restart. In-flight turns and Codex runs stop. Run one server per database.

## ChatGPT subscription through Codex

This option is off by default. A separate test requires a non-root POSIX user signed into [Codex CLI](https://developers.openai.com/codex/auth) with their own ChatGPT account. Remove API credentials and endpoint overrides. Use an isolated profile and synthetic material. Create the local member first. Stop the server and supply the company ID and login of the intended member.

```sh
python3 -m pilot.web --codex-for north alex
```

Replace `north alex` with your test identifiers. Only that author can use the operator's subscription. The task must use the subscription route for its reviewer stage. Enable the personal subscription toggle in the workspace as well. The CLI login is verified separately. Choose Start Codex in the workspace and confirm data transfer. Telegram cannot start a live session.

Once confirmed, Codex receives the synthetic report, SHA, accepted instructions and current analysis history including replies. A paired Telegram chat also receives messages. Keep client data and secrets out. Each turn uses an empty directory, read-only mode, [structured output](https://developers.openai.com/codex/noninteractive/) and a 90-second deadline. Subscription allowances may apply. Paid API execution is unavailable here. Restart without the flag to disable it.

The pilot shares the project's subscription CLI functions. Production agents and the Control Plane queue stay separate. The verifier report and analyst comments are stored separately. Run offline CLI and Telegram tests with `python3 -m unittest discover -s pilot/tests -p test_executor.py`.
