# AI Orchestra · Release readiness

[Русский](README.md) · **English**

The branch is green. Someone just pushed another commit. Can you send this candidate for review?

AI Orchestra compares the **full candidate SHA** with the commit recorded in each required piece of evidence. The report shows what matched, when it was checked, what blocks review and which file hashes to verify. A human decides whether to release. This tool never merges a PR or deploys code.

**[Get your first report in five minutes](docs/pilot/quickstart.en.md)** · [Matching evidence](demo/reports/ready.md) · [Stale evidence](demo/reports/blocked.md)

You need the extracted example and Python 3.12. Everything runs offline without keys, GitHub, Docker or a server. The artifacts are synthetic. No CI jobs or models run.

## Team pilot

**[Start the local workspace](docs/pilot/workspace.en.md)** · Run `python3 -m pilot.web`. On Windows use `py -3.12 -m pilot.web`. The local database keeps companies, memberships, history and simulated budgets.

[Try five roles and route selection](docs/pilot/team.en.md) in a temporary database. A company can simulate using both a ChatGPT subscription through Codex and the OpenAI API. Task and stage choices incur no charges.

[How it works](docs/pilot/guide.en.md) · [Pilot acceptance](docs/pilot/acceptance.en.md) · [Documentation index](docs/INDEX.en.md)

The local example is available now. Hosted access and distribution terms are pending review.

Use Woodpecker exclusively for CI. Keep GitHub Actions disabled for pilot submissions.
