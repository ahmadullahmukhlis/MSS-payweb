# Add authorized presence membership lifecycle and bounded inventory

- `validate_membership`
- `require_membership_access`
- `join_checked`
- `renew_checked`
- `leave_checked`
- `member_page`
- `member_report`
- `require_complete_page`
- `member_changes`
- `prune_authorized`

Test: `python -m pytest -q tests/test_presence_membership_contracts_20261219.py`. CI pending.

Membership authorization must bind the authenticated user to the connection and subject. Snapshots can change between reads; prune uses the existing unbounded global operation.
