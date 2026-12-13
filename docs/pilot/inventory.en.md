# Inventory · 13 December 2026

[Русский](inventory.ru.md) · **English** · [Index](../INDEX.en.md)

Public GitHub snapshot before pilot changes. Each row shows the `ci/woodpecker` status reported for that branch tip only. CI server logs were not independently inspected.

| Branch or PR | Commit | Woodpecker | Base |
| --- | --- | --- | --- |
| main | [`82a57b11fb01fc05cd7b7b3755065e36e6d0ea79`](https://github.com/m9117882424/ai_orchestra/commit/82a57b11fb01fc05cd7b7b3755065e36e6d0ea79) | [success](https://ai.equippulse.com/ci/woodpecker/runs/1.html) | — |
| [#4](https://github.com/m9117882424/ai_orchestra/pull/4) | [`c5cb6a8e37b9e2e83a88b763dcc1e3046594a6c6`](https://github.com/m9117882424/ai_orchestra/commit/c5cb6a8e37b9e2e83a88b763dcc1e3046594a6c6) | [failure](https://ai.equippulse.com/ci/woodpecker/runs/2.html) | main |
| [#46](https://github.com/m9117882424/ai_orchestra/pull/46) | [`1a58dc433a8f0ea9ddd0ea104cf4fb6199288025`](https://github.com/m9117882424/ai_orchestra/commit/1a58dc433a8f0ea9ddd0ea104cf4fb6199288025) | [failure](https://ai.equippulse.com/ci/woodpecker/runs/3.html) | main |
| [#57](https://github.com/m9117882424/ai_orchestra/pull/57) | [`979c977f81311717fb90bc1be8bc7fc6b5f5ebe3`](https://github.com/m9117882424/ai_orchestra/commit/979c977f81311717fb90bc1be8bc7fc6b5f5ebe3) | [success](https://ai.equippulse.com/ci/woodpecker/runs/4.html) | main |
| [#58](https://github.com/m9117882424/ai_orchestra/pull/58) | [`e16588540e61e7cd255d6bb339e4bc5aad24114e`](https://github.com/m9117882424/ai_orchestra/commit/e16588540e61e7cd255d6bb339e4bc5aad24114e) | [success](https://ai.equippulse.com/ci/woodpecker/runs/5.html) | #57 |
| [#61](https://github.com/m9117882424/ai_orchestra/pull/61) | [`db843854e14d6b5f719dcd64c497cae66622a9ba`](https://github.com/m9117882424/ai_orchestra/commit/db843854e14d6b5f719dcd64c497cae66622a9ba) | [success](https://ai.equippulse.com/ci/woodpecker/runs/6.html) | #58 |

GitHub reported conflicts on #4 and #46. Part of the quoting fix from #4 is in main. #46 requires migration history reconciliation. #57, #58 and #61 are stacked drafts. The latest #61 status supersedes a failure on an older SHA. Isolation, runtime behavior and provenance still need separate acceptance.

## What can be reproduced

- This package provides the [local workspace](workspace.en.md), the [offline check](quickstart.en.md) and [team simulation](team.en.md) without a connection.
- The original operator path `scripts/codex_task.py` needs a separate Git checkout, CLI and login. Its files alone do not create a workspace execution.
- In the original workspace, `POST /api/tasks/{task_id}/execute` selects `codex-subscription`. With no configured token path the code returns 503 before enqueue. Explicit `opencode` with the paid switch off returns 403. This separate lab route stays disconnected from the demo.
- [#49](https://github.com/m9117882424/ai_orchestra/issues/49) remains open. October staging records include failed and successful three-role reviews. The November snapshot covers a different candidate. There is no fresh confirmation for the current workspace build.
- [#56](https://github.com/m9117882424/ai_orchestra/issues/56) remains open. Developer permissions, Git writes and release execution are outside the pilot. Current manager authentication is shared. Task lists and report lookup lack company membership checks. Shared customer access is blocked.

Woodpecker checks configuration, dependencies, Compose boundaries and tests. Image builds and Docker daemon tests are outside that pipeline. GitHub reports validate.yml as active on pushes and PRs. This pilot uses Woodpecker only on the PR event. Include `[skip actions]` in the pilot commit to suppress automatic GitHub Actions. Verify the new branch separately on the full SHA.
