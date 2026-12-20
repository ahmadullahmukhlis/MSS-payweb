# Add authorized presence membership inspection and lifecycle contracts

Ten operations:
- `validate_membership`
- `require_authorized`
- `leave_authorized`
- `member_page`
- `iter_member_pages`
- `collect_members`
- `member_report`
- `connection_status`
- `require_live_connection`
- `renew_or_expired`

Run `python -m pytest -q tests/test_presence_membership_contracts_20261217.py`. CI pending.

Each page is reauthorized; results are not a consistent snapshot. Authentication and subject ownership rely on the supplied authorization callback.
