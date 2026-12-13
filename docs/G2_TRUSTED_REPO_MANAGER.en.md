# G2.2 · Trusted repository manager

[Русский](G2_TRUSTED_REPO_MANAGER.md) · **English**

> Condensed technical edition. See the original for full procedures.

This is the sole service authorized to perform read-only Git network operations. It owns bare mirrors, with no model, write or deployment credentials. Other services can request validation but cannot fetch sources directly.

## Synchronization

1. Claim a pending or due repository under a bounded, generation-fenced lease. Recheck enabled state, canonical remote and host-bound profile.
2. Reject ambiguous URLs and non-public DNS results. Pin the validated address, verify TLS or an approved SSH host key, disable redirects, prompts, untrusted configuration and hooks. Scope credentials to the approved remote.
3. Discover the default branch, fetch into the managed bare mirror, prune obsolete references and verify object integrity. Publish readiness only with verified branch and full commit. Never publish after losing the lease.
4. Classify failures without exposing secrets. Retain failure count, timing, backoff and safe error codes. Recheck the repository before consumption and refuse stale or invalid bindings.

For an authorized rollout, verify schema, permissions, network isolation, repeat sync, failure recovery, stale-worker rejection and rebuild from the canonical source. Treat mirrors as reconstructible cache. Resume using the prior compatible image and settings if validation fails.
