# Architecture and trust boundaries

[Русский](ARCHITECTURE_V1.md) · **English**

> Condensed technical edition. See the original for full procedures.

The manager accepts work and records decisions. PostgreSQL stores audited state. The execution plane handles read-only review or separately authorized work. Product business logic, credentials and deployment runtimes remain outside the platform.

## Data flow

Repo Manager validates a remote and populates a mirror. Workspace Manager binds a task to an immutable commit and inspects its standalone workspace. An execution worker verifies the binding before analysis. Disposable checks operate on a copy through the host broker. QA and an independent reviewer examine the evidence.

The subscription worker and optional OpenCode gateway have different credential and network boundaries. Provider keys stay in Model Router. Keep the database off the model network and web ports on loopback. Isolate private workspaces, restrict outbound traffic and bound CPU, memory, PIDs and disk. A prompt cannot enforce these controls.

Record decisions, run IDs, digests, limits and uncertainty. A successful process alone grants no external permissions. Verify backups by restoring to an isolated database before accepting a rollout.
