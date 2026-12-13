# High-assurance architecture policy

[Русский](HIGH_ASSURANCE_ARCHITECTURE.md) · **English**

> Condensed technical edition. See the original for full procedures.

Treat repositories, build scripts, network responses and model outputs as untrusted. Separate management, execution, provider and Git credential boundaries. Each run needs immutable identity, an isolated workspace, a verifiable input baseline and a bounded lifetime.

Use scoped identities, default-deny privileges, controlled network destinations, verified remotes and trusted Git configuration. Restrict model access to approved data. Record the provider, model, configuration and evidence origin. Keep credentials out of prompts, workers and logs.

Persist intent before external effects. Fence leases, reconcile uncertain outcomes, reject ambiguous state and bind approvals to exact action digests. Version schema and dependencies. Test upgrades and restoration from independently verified backups. Review supply chain and immutable image provenance.

Use independent QA, review, security checks and risk-specific assurance profiles. Monitor latency, errors, limits, audit and evidence gaps. Exercise process loss, duplicate delivery, partial writes, hostile input, rollback and incident response before promotion. Human authority is required for sensitive changes. The policy specifies targets, with implementation status assessed per build.
