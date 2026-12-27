# Reporting a security issue

Use the [private reporting form](https://github.com/ironlegends/flamegraph-kit/security/advisories/new) when available. If unavailable, open an issue requesting a private contact channel without technical details. Include the affected version and a small synthetic example only in the private report.

## Working with profiles

Keep traces local. Frame names, command lines, paths, revision names and URLs can contain private information. Reports and graphs preserve input labels. Inspect them before sharing. Limit the size of incoming profiles, use a disposable working directory and review commands before running them. The kit requires no background service, account or elevated permission. Profilers and installation clients can have separate requirements.
