# Operator microtasks

[Русский](CODEX_MICRO_SPRINTS.md) · **English**

> Condensed technical edition. See the original for full procedures.

The October 2026 operator procedure applies to a separately authenticated subscription CLI. Use one bounded task, one worktree and one target commit. The protected wrapper is `scripts/orchestra_task_entrypoint.py`. It delegates to `scripts/codex_task.py`.

Keep model runs sequential. State the contract, permitted files, acceptance check and target command in the prompt. The wrapper defaults to 300 seconds for read-only roles and 420 for development, with explicit bounds of 60–600 seconds. Check subscription availability and stop on unknown billing. Do not switch to a paid route.

Preserve run metadata, the final text and event log. An empty final answer or missing `turn.completed` makes a zero exit incomplete. On timeout stop descendants, inspect partial work and retain logs. Scope a smaller follow-up before retrying. Historical measurements apply only to their recorded run.
