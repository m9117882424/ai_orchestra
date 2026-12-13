# G3.1 · Disposable runner

[Русский](G3_DISPOSABLE_RUNNER_BOUNDARY.md) · **English**

> Condensed technical edition. See the original for full procedures.

Only host-side `runnerd` can use the host Docker API. The Unix socket accepts canonical request, workspace and execution IDs, an immutable commit, preflight digest, argument vector and bounded timeout. The caller cannot select host paths, image, mounts, privileges or environment.

Expose only the exact read-only workspace subpath. Verify its Git manifest, copy into a fresh tmpfs and run there. Use a pinned local image ID, no pull, no network, UID 10001, read-only root, dropped capabilities and bounded CPU, memory, PIDs, time and output. Never pass credentials or the Docker socket.

After every outcome confirm removal. Use `cleanup_uncertain` when cleanup cannot be verified. On disposable infrastructure verify isolation from a sibling workspace, absence of secrets, mismatch rejection, timeouts and unchanged source. Review the image and toolchain supply chain before stronger assurance claims.
