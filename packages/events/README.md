# MSS PyWeb events

Synchronous and asynchronous events and scoped subscriptions. Laravel Illuminate-inspired companion distribution using the matching core.

Use with subscription(events, 'created', listener) to register a temporary synchronous event listener and reliably remove only its own registration. Intended for application-owned event dispatch and testing; no distributed delivery guarantee.

Build with `python -m build packages/events`. Install with matching core wheel. Not published to PyPI. Full Laravel parity is not claimed.
