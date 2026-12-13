# Local verifier architecture and operations

[Русский](guide.ru.md) · **English** · [Quick Start](quickstart.en.md)

## Architecture

The [verifier](../../demo/check.py) accepts 40 hexadecimal characters. The requested SHA is independent of the evidence. For v1 the verifier pins the SHA-256 of the [manifest](../../demo/v1/manifest.json). The manifest identifies the required checks and SHA-256 hashes of two JSON files. Filenames come from the verified policy.

For each check the verifier reads one local file once, validates the digest of those bytes, check name, explicit outcome and full SHA. Only a complete match can pass to human review. Documentation and tests use the expected examples in the manifest. The verifier computes its decision independently.

The [team example](team.en.md) calls the same function. Local SQLite stores company, team, hashed random access token, permissions, limits, route plan and report. One transaction covers reservation and persistence. List and report lookups use the same access filter.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| `SHA MISMATCH` | Compare the full IDs. Obtain fresh evidence for this candidate. |
| `UNVERIFIED` or manifest error | Check for missing files and LF line endings. Compare with a trusted copy of the same version. Never rewrite the expected hash to get a pass. |
| Input error | Supply the full SHA without abbreviations, branch names or URLs. |
| Route unavailable | Check the personal connection, role grant and available slots. Require an explicit decision before changing provider. |

## Security and limits

The example does not read Git, check issuer signatures or live freshness, connect to CI or a hosted workspace, or call models. Synthetic SHAs do not represent commits in this repository. Hashes detect file changes when the verifier itself is trusted. Replacement of both verifier and data is outside this boundary. A real decision requires a trusted source of status and independent artifact provenance checks.

The [workspace](workspace.en.md) adds local login and persistent history on one computer. Local filesystem access is trusted. Members must never receive the SQLite database or server filesystem access. The temporary example provides no network login, secret store, resilient job queue or monetary accounting. Keep customer data out of it. [Acceptance and release steps](acceptance.en.md).
