# Add authorized live presence counts without exposing member identities

Call presence_count with the authenticated subject and explicit channel authorization. Counts exclude expired memberships and deduplicate subjects across connections. The result exposes no membership IDs. Use only for channels where aggregate occupancy is permitted.
