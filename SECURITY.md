# Security policy

Security fixes target the main branch. Use GitHub private vulnerability reporting under Security if enabled. Otherwise open a public issue requesting a private reporting channel without disclosing details. Never post exploit details, user data, logs with file paths or real recordings. Include the affected revision and a minimal synthetic reproducer privately.

Cueweave reads a local file chosen by the operator. It has no network client, credential store, telemetry or automatic resource resolution. Keep path selection under trusted control. Restrict file size, record count, CPU and memory outside the library before processing untrusted collections. A line limit does not bound total memory. Command arguments may appear in shell history. Use the in-process API for sensitive queries.

Treat all results as untrusted input. Escape text for the output context, handle bidirectional characters carefully and map IDs through your own access-controlled registry. Origin labels are supplied by the data producer and cannot establish authenticity.

Review changes to workflow permissions, pinned tools and lockfiles manually. Keep secrets out of pull request workflows. Check advisories before each release.
