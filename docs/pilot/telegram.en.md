# Task conversations and Telegram

[Русский](telegram.ru.md) · **English** · [Workspace](workspace.en.md)

## Try it without Telegram

1. Run `python3 -m pilot.web` beside the README. On Windows use `py -3.12 -m pilot.web`.
2. Run example 2 under Check a SHA. Choose Discuss task in the report. Orchestra asks what the check should cover.
3. Send “Compare the tested SHA with the candidate”, then “Check for a review”. Expand Current instructions. Version two contains both lines. Select Replace instructions to rewrite the entire brief.
4. Without an assigned reviewer, the author confirms their own revision. With an assigned reviewer, only that reviewer can approve, return or ask for clarification. An edit invalidates the previous approval. A question requires an answer from the author. Decisions expire 24 hours after a revision is proposed.
5. Inspect the report. Example 2 stays **BLOCKED** after any decision. Check a new SHA separately.

The task retains the instructions. The workspace displays its latest 40 events. Orchestra asks a question based on the check result and requests a decision on the text. After approval the author can [start an analysis](executor.en.md) and select a mode. Demo mode runs without a model. Accepting text cannot change evidence or authorize spending, Git writes, merges or releases.

## Optional connection

The workspace runs locally with the bot off. Use a dedicated test bot for one company and ensure no other client is polling it. Keep the workspace running and connected to the internet. Leave the existing notification bot alone.

1. As company owner, create a bot through [@BotFather](https://t.me/BotFather) using `/newbot`. Paste the token only into Chats → Telegram → Bot token. Click Connect to Telegram and verify the username. An existing webhook prevents connection and remains unchanged.
2. Each person with task access chooses Pair private chat in their workspace. Send the displayed `/start` command with its single-use code privately to this bot. Enter the code from the reply in the workspace. Complete both steps within 10 minutes. Start over after five failed attempts. Never share these codes.
3. Run a check. Linked authors and assigned reviewers receive new cards. For older tasks, send `/tasks` and choose a card. The workspace language at pairing sets the bot language.
4. To disconnect, select Unlink my chat or send `/unlink`. The owner can disconnect the entire company. Reconnect the bot and pair chats again after restarting the workspace. Task history persists.

| Action | In the private chat |
| --- | --- |
| Add instructions | Reply to the latest card with text. While the analyst awaits an answer, this continues analysis without changing the brief. When multiple tasks exist, use Reply on the specific card. |
| Rewrite instructions | Reply with `/set Compare the SHA and verify digests`. Total length is limited to 1,200 characters. |
| Ask for clarification | The assigned reviewer replies to the card with text. The author receives the question. |
| Accept or return | Use Accept or Return on the latest card. A plain “yes” or “no” cannot record a decision. |
| Recover a missing card | Send `/tasks`. Uncertain deliveries are never automatically repeated. |

## Data and scope

Use synthetic data only. Telegram and whoever controls the bot token can receive task messages and SHAs. Keep secrets, customer information and work materials out of conversations. The running process keeps the token in memory. Pairing codes are checked against hashes. Local SQLite stores chat messages, decisions, pairing identifiers and update progress. Unlinking stops future deliveries. It does not erase Telegram history. If the token is compromised, revoke it through @BotFather.

The workspace uses outbound HTTPS calls to the [Telegram Bot API](https://core.telegram.org/bots/api#getupdates). No public URL is required. Groups and forwarded messages are ignored. Leads can read their team's tasks in the workspace and only receive their own tasks in Telegram. Administrators manage members without chat access. Changes to roles or teams and revocation invalidate the binding. The operational notification service and Control Plane remain separate.

Run `python3 -m unittest discover -s pilot/tests -p test_telegram.py` for offline tests. Review data handling requirements before using a dedicated test bot. Apply the [pilot acceptance criteria](acceptance.en.md) before external access.
