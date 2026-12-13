# Operator platform

[Русский](PLATFORM.md) · **English**

> Condensed technical edition. See the original for full procedures.

The platform coordinates tasks, source workspaces, independent checks, approvals and durable evidence. The public pilot uses a separate offline verifier. The platform requires an operator, a reviewed configuration and dedicated infrastructure. Check the actual source SHA, image IDs, schema and worker status before using any historical runbook.

## Execution paths

- The operator CLI uses `scripts/codex_task.py` with a clean repository, a task ID, a local prompt file and an authorized non-root identity. Read-only roles are architect, QA and reviewer. Developer writes require a separate approval and explicit flag. Preserve `run.json`, `events.jsonl` and `final.txt`. Operator files are independent of the Control Plane database.
- The subscription worker claims a verified task workspace through a scoped broker. Configuration and login must be separate from the operator. A missing configured token path returns 503 before enqueue. No automatic paid fallback.
- OpenCode uses an inference gateway and Model Router. Provider credentials belong only to the router. The lab commands `make shared`, `make separate` and `make smoke` can contact billable services. Keep them out of this pilot.

## Operating boundaries

The manager stores tasks, budgets, approvals, audit events and executions in PostgreSQL. Repo Manager owns remote access. Workspace Manager prepares and inspects local snapshots. Runner Manager reaches a constrained host broker. No agent has a Docker socket, production credentials or implicit authority to publish changes. Human approval records a decision. Git writes and deployments require independent permission.

A full lab traditionally needs Ubuntu, four vCPUs, 8 GiB RAM and Docker Compose v2. Keep web ports bound to loopback. Keep operational, provider and repository credentials separate and out of Git. Never expose a shared manager login to clients.

Use the pinned development lock and `make test` for project tests. `make validate` requires Docker CLI with Compose and reviewed test configuration. Before an approved upgrade, capture a verified backup and prove restore, inspect exactly one migration head, drain writers, apply the reviewed migration and check the schema. Bring up only authorized services. Compare IDs, health and read-only execution results. Stop on drift and use the compatible rollback plan.
