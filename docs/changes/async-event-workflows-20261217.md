# Add asynchronous listener lifecycle and bounded dispatch reports

Ten operations:
- `event_names`
- `listeners`
- `listener_count`
- `remove_listener`
- `listen_once`
- `listen_many`
- `clear_listeners`
- `dispatch_required`
- `dispatch_batch`
- `dispatch_report`

Run `python -m pytest -q tests/test_async_event_workflows_20261217.py`. CI pending.

Dispatch is sequential and stops on exceptions; batch operations are not transactional. One-shot registrations are scoped to one bus and event loop.
