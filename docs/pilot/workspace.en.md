# Local company workspace

[Русский](workspace.ru.md) · **English** · [Home](../../README.en.md)

Create a company, check a SHA, manage permissions and download a report. Use synthetic identities and unique test passwords. The workspace runs on one computer. Models are disabled by default. [Interactive analysis](executor.en.md) supports a demo and an opt-in subscription mode. There is no API billing. [Task conversations](telegram.en.md) work locally. The owner can optionally connect a Telegram bot.

## Start

Extract the package and open a terminal beside the README. Run Python 3.12. On Windows use `py -3.12 -m pilot.web`.

```sh
python3 -m pilot.web
```

1. The browser opens locally. If necessary, copy the complete address from the terminal. Use `--no-browser` to skip opening a window. The initial setup link contains a single-use code valid for 15 minutes. Keep it private.
2. Choose a company ID, owner username and a separate 12–128 character password. IDs use Latin letters, digits, hyphens and underscores. Keep these details. The pilot has no password reset.
3. Open “Check a SHA” and run example 1 then example 2 from the [v1 fixture](../../demo/v1/manifest.json). Compare the tested SHA and expand each artifact digest. Download Markdown. The [Quick Start](quickstart.en.md) lists expected outcomes.
4. Press Ctrl+C in the terminal to stop. Restart to access the same company and history. To add a separate test company, stop the process and run `python3 -m pilot.web --new-company`. If the port is busy add `--port 8878`.

## Team access

In Team, create a department and add an employee or reviewer. Activation codes are single use and expire in 15 minutes. Open a clean browser profile on the same computer, navigate to `http://127.0.0.1:8877/` without a setup code and choose “I have an activation code”. The user chooses their own password. Sessions expire after eight hours. Changing roles or departments and revoking membership invalidate sessions. Renew the code after editing a pending member.

Check the [role matrix](team.en.md). Owners and administrators are trusted operators who can provision lead accounts. Records are scoped by company and by the originating department at submission. Reviewers require explicit assignment. Moving a lead changes their scope. The server checks permissions for collection, direct lookup and download routes.

## Subscription and budget

- The owner starts with a simulated personal subscription and 30 company slots. Other authors enable their own simulation in Connections. Each author can create ten distinct tasks.
- API starts disabled. The owner sets the remaining stage slots, a simulated budget in USD cents and a nominal price per API stage. Then grant API to a role. Saving replaces the remaining balance. These values do not represent OpenAI pricing.
- To mix connections select subscription and override only QA to API. Expand “Routes and report digest”. Each new task reserves three stages. Missing subscription access or insufficient funds roll back the whole operation. No route switching occurs.
- Repeating identical inputs under the same role policy reopens the saved check. Lost positive evidence prevents delivery of a previously positive result. Route simulation cannot change the SHA decision.

## Boundaries

The server listens on 127.0.0.1 only. SQLite lives in the OS profile at `~/.ai-orchestra-pilot/workspace.sqlite3`. Do not commit the database or expose this process through a tunnel. Local administrators can access local files. Hosting requires separate secured infrastructure, identity and key management, monitoring and [acceptance](acceptance.en.md). This workspace leaves the existing Control Plane unchanged.
