# Company roles and connections

[Русский](team.ru.md) · **English** · [Quick Start](quickstart.en.md)

For browser use, start the [local workspace](workspace.en.md). For a separate temporary simulation, run these commands from the example root. The first uses a subscription for all stages. The second sets the task default to API. The third selects API only for QA.

<!-- routes -->
```sh
python3 -m pilot
python3 -m pilot --route api
python3 -m pilot --qa api
```
<!-- /routes -->

Each run creates a temporary SQLite database, provisions distinct random credentials, stores a report and checks access after reopening the database. The example removes its temporary database on exit. `SIMULATION` means **no model was called**. It reads no keys. The report comes from the same v1 evidence.

## Access matrix

| Role | Pilot permissions |
| --- | --- |
| Company owner | Provisions admins and other roles, revokes access, sets limits and routing policy. Reads own tasks. |
| Administrator | Adds and disables leads, employees and reviewers. Cannot read task contents or change budgets. |
| Team lead | Creates tasks and reads the team’s tasks and reports. |
| Employee | Creates tasks, chooses permitted routes and reads own reports only. |
| Reviewer | Reads only explicitly assigned tasks and reports within the company. |

Submitting work requires a configured role policy. An author may designate a separate reviewer within the company. The human `reviewer` role grants read access. The `--reviewer` flag routes an analysis stage. It does not assign a person.

## Route selection

1. The owner sets allowed routes by role and remaining company limits. Both limits start at zero. API access starts disabled. Subscription work requires the author’s personal connection.
2. A stage choice (`--architect`, `--qa` or `--reviewer`) takes precedence over the task choice (`--route`), then the author’s role default. Values are `subscription` and `api`. Each stage uses a single route.
3. All three stages reserve capacity together. Errors, exhausted capacity or a missing personal connection stop work. The service never switches to a paid route automatically. One slot represents a simulated stage. Monetary and token budgets require separate controls. Each member may submit ten tasks per demo database.
4. Reusing a request ID with the same author and inputs returns the saved result. Changing inputs under that ID fails. The service verifies report SHA-256 on read.

## Before integration

Subscription access needs individual Codex sign-in and an eligible workspace. Login material stays with its holder. API access will require a server-side organizational secret, a spending cap before dispatch and reconciliation of actual usage. Unknown cost stays unknown. Keep personal credentials and API keys out of member sessions and model inputs. Terms, isolation and spending controls need separate acceptance.

[Codex authentication](https://developers.openai.com/codex/auth) · [Business terms](https://openai.com/policies/services-agreement/) · [Acceptance](acceptance.en.md)
