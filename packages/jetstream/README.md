# MSS PyWeb jetstream

Apply the existing team and active-team migrations. Use authenticated team selection, then TeamPermissions.require within business transactions. Active selection does not replace current membership checks. Enforce tenant scope in every business query.

Build with `python -m build packages/jetstream` and install the matching core wheel together with this companion. The existing wheel validation workflow discovers this manifest. No publication or full Laravel package parity is claimed.

## Integrated runtime APIs

Import `member_page`, `pending_invites` directly from this companion. Existing authentication, data scope and policy requirements apply; consult the corresponding core service docs.
