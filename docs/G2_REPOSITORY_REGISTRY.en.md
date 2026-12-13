# G2.1 · Repository registry

[Русский](G2_REPOSITORY_REGISTRY.md) · **English**

> Condensed technical edition. See the original for full procedures.

The registry records repository identity and policy. Repo Manager alone performs network operations. A new entry starts at `pending_validation`. Execution requires an enabled, verified `ready` record.

Store a UUID, unique normalized name and HTTPS remote, host, provider, execution profile, assurance tier, domain profile when required and an opaque credential reference. Operational fields such as branch, SHA, sync timestamps and failure state belong to the manager.

Reject credentials, query strings, fragments, ambiguous path segments, nonstandard ports, IP literals and reserved hosts. Keep secrets out of URLs, responses and logs. Validate again before network access.

Use `/api/repositories` for creation and listing, retrieve the current version before patch or validation, and reject a stale expected version. Record changes and audit events together. Test duplicates, invalid references, unsupported profile combinations and loss of trust before allowing execution.
