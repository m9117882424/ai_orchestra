# G5 · Optional Telegram notifications

[Русский](G5_TELEGRAM_NOTIFICATIONS.md) · **English**

> Condensed technical edition. See the original for full procedures.

The notifier reads only approved audit events through a separate, read-only database identity. Do not connect it to the pilot. Limit messages to predefined text, a shortened ID, Istanbul time and a workspace link. Exclude personal data, titles, raw audit payloads and secrets.

Before enabling the service obtain owner approval for the destination, test with an isolated sink, check least-privilege access and verify the exact concurrent B-tree index on `(created_at,id)`. Mount the DSN and bot credential as separate private files. Keep credentials out of Docker environment and logs.

On first start persist the database time and cursor atomically. Keep one writer per SQLite state volume. Resume from the saved cursor, overlap scans by 120 seconds and reconcile seven days hourly. Retain delivered IDs for 90 days. A late commit outside the window can be missed. A crash between delivery and state persistence can repeat a message.

The normal limit is ten messages per minute. Persist Telegram retry delays through restarts. Stop on unrepresentable delays and inspect before resuming. Preserve the cursor and disable the optional service on rollback.
