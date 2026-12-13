# G2.3 · Durable task workspaces

[Русский](G2_TASK_WORKSPACES.md) · **English**

> Condensed technical edition. See the original for full procedures.

Every execution binds one trusted repository, immutable base commit, branch, workspace ID and path. Workspace Manager creates a standalone checkout from a read-only mirror. It owns preparation, inspection and conservative cleanup.

During preparation, verify identity and tree, remove remote authority, write the Git manifest and activate atomically. Persist evidence under a fenced lease. Before execution compare the runtime manifest, branch, HEAD, tree, tracked content and clean status with the durable binding. Refuse ambiguous state.

After work, inspect changes and retain evidence. Use `GET /api/workspaces` or the individual workspace endpoint to inspect the lifecycle. Cleanup requires the exact expected version, terminal execution and evidence of a clean workspace. Preserve changed, missing or uncertain cases for manual review.

Back up the managed volume consistently with PostgreSQL. On an isolated restore, reconcile paths, IDs, manifests, Git object integrity and status. Check crash recovery, concurrent claims, trust revocation, preflight mismatch and cleanup refusal. Build commands belong in disposable runners.
