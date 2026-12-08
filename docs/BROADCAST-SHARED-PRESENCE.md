# Database-backed presence membership

Install PresenceMember through a reviewed migration. Join or renew memberships from authenticated WebSocket connection handlers, with server-generated connection IDs and trusted subjects. Leave on disconnect and prune expired entries periodically. This stores shared presence but does not automatically broadcast join/leave events.

Run `pytest tests/test_broadcast_shared_presence.py`.
