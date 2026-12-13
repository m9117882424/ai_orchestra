# Read-only repository SSH transport

[Русский](REPO_MANAGER_SSH_DEPLOY_KEY.md) · **English**

> Condensed technical edition. See the original for full procedures.

Keep the canonical registry remote and mirror origin in HTTPS form. A host-bound private profile selects SSH only for `ls-remote` and `fetch`. Use a dedicated read-only deploy key for one authorized repository.

Keep the profile outside Git with mode 0600. The secret directory belongs to root with mode 0700. The key belongs to UID/GID 10001 with mode 0400. Mount a separately verified known-hosts file read-only. Check the current fingerprint against [GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints).

Restrict transport to the approved host and upload-pack. Require strict host verification, revalidate DNS, pin the selected address, and disable agents, forwarding, passwords, proxies and user configuration. Only Repo Manager receives the key.

On a disposable instance submit validation at the current repository version, compare branch and commit with the remote, verify repeat fetch, fsck and sanitized audit events. On failure restore the prior compatible manager image and overlay. Never force readiness in the database.
