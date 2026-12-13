# G3.2 · Durable runner jobs

[Русский](G3_DURABLE_RUNNER_JOBS.md) · **English**

> Condensed technical edition. See the original for full procedures.

Runner Manager consumes jobs from PostgreSQL and reaches the constrained runner socket. It has no Docker socket, source volume or provider credentials. The server copies source identity from a verified execution contract v2.

Enqueue requires a trusted ready repository and workspace, identical runtime and durable digests, an idempotency key, argument vector and bounded deadline. Repeating identical inputs returns the same job. A changed payload under that key fails.

Claim rows with locking and a monotonically increasing generation. Recheck trust before dispatch. Allow time for cleanup before any reclaim. Reject stale writes. Require pinned image identity, timestamp, exit status consistency and cleanup confirmation for terminal outcomes. Preserve bounded logs, explicit rejection and uncertain cleanup states.

The optional overlay needs an existing socket and its group ID. Validate manager crash recovery, no immediate duplicate execution, trust revocation and unchanged source in an isolated smoke test. September acceptance records apply only to the versions named there.
