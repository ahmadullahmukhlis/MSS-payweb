# event-async-dispatch-policy

Bound concurrent listener invocation and preserve result ordering. Synchronous callbacks run on the event loop and must not block. Exceptions are returned for caller handling.

Import from `pyweb.event_async_dispatch_policy`. Run `python -m pytest tests/test_event_async_dispatch_policy_1494.py`.
