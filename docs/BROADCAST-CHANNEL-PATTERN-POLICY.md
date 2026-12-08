# Explicit broadcast channel authorization rules

Pass ChannelPolicy as the authorize callback to existing broadcast routers. Rules bind dot-separated channel parameters to explicit ownership checks. No match or ambiguous matches deny access. Callbacks must be synchronous and fail closed.

Run `pytest tests/test_broadcast_channel_pattern_policy.py`.
