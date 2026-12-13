# Execution Platform V2.1 roadmap

[Русский](ROADMAP_EXECUTION_PLATFORM_V2.md) · **English**

> Condensed technical edition. See the original for full procedures.

The platform targets auditable development on approved repositories. Keep task state durable, bind approvals to immutable objects, isolate every workspace, restrict credentials, reconcile effects after failure and require independent verification proportionate to risk.

| Stage | Scope |
| --- | --- |
| G0 | Historical lab baseline. |
| G1 | Durable execution, schema checks, reproducible dependencies and recovery. |
| G2 | Registry, trusted read-only remote access and per-task Git workspaces. |
| G3 | Disposable checks, fenced runner jobs and controlled checkpoints. |
| G4 | Durable evidence, child runs, result packages and observable progress. |
| G5 | Future controlled external actions require separate approval and reconciliation. |
| G6 | High-assurance operation needs independent review, stronger isolation and recovery tests. |

Historical acceptance belongs to its recorded commits. The subscription broker still needs runtime acceptance for the target environment. Review the current inventory before planning upgrades. External writes, automated delivery and regulated-domain claims are outside the local pilot.
