# Pilot roadmap and release procedure

[Русский](acceptance.ru.md) · **English** · [Index](../INDEX.en.md)

## December 2026 acceptance criteria

| Deadline | Evidence to collect |
| --- | --- |
| Dec 18 | A trusted v1 copy gives two matches for the first SHA and blocks the second. Removing or modifying required evidence blocks even the first SHA. Each report includes UTC time, requested and tested SHAs and hashes. |
| Dec 23 | Both Quick Starts produce the expected exit codes from clean copies. A new user independently finds the first report within five minutes. Check language pairs, local links and agreement with the manifest. |
| Dec 28 | Either an isolated workspace passes every check below or the offline kit contains the README, demo and two reports. Establish rights and approve the contents before sharing. |
| Dec 31 | After permission to contact testers, collect one or two responses covering discovery, the SHA mismatch and usefulness for a team. Discuss price after validating the workflow. |

## Before inviting anyone

1. Pin the build to a commit. Submit through the isolated UI with synthetic data and read-only source access. Retrieve the report and record versions, run ID and digests.
2. Provision two separate accounts. Verify mutual denial across task lists, direct URLs, downloads, logs and workspaces. Test team reassignment, revocation and assigned reviewer access. Repeat across companies with identical user names.
3. Record limits for users, disk, processes, time, networking and spend. Disconnect the subscription and exhaust capacity. Verify zero API calls. Use test doubles for both connections in this pilot.
4. Restart the service, worker and database during work. Replay the request and compare task, reservation and report counts and SHA-256. Reject stale workers and recover interrupted work. The SQLite exercise covers only local persistence.
5. Any failure keeps the hosted pilot closed. Use the offline kit. Publishing a site, sending invitations and posting on Lounge each require separate approval.

## Change procedure

Update both languages in one branch and PR. When fixtures change, version the data, review and pin the manifest digest, refresh reports and verify a clean copy. Run `make pilot-check` at the root, then project checks. Review the exact SHA, Woodpecker result and diff. Obtain owner approval before publishing the branch and PR. Merge and deployment require separate decisions. To roll back the local kit, return to the previous copy. No existing workspace migrations are required.

## Distribution

The [reviewed base](https://github.com/m9117882424/ai_orchestra/commit/82a57b11fb01fc05cd7b7b3755065e36e6d0ea79) has no project license. Before sharing, verify ownership, contribution rights, code, text, fixtures and applicable third-party and provider terms. Approve evaluation permission or licensing for the exact package. [GitHub licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository).

## Tester message draft

Could you spare five minutes to try AI Orchestra’s offline release check? Please use only the sample data. Could you find and repeat the first check without help? What changed between the reports, and did you spot the SHA mismatch? Would you forward this report to your team? What would you change?
