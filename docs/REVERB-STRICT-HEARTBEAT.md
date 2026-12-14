# Strict heartbeat lifecycle
HTTP PUT now renews only a live, owned connection using one conditional SQL update. Unknown, expired, or foreign connection IDs receive the same denial. Clients must issue POST to obtain a new server-generated connection after expiry. Existing direct Presence.join callers retain their explicit join semantics. Multi-process and external database tests remain required.
