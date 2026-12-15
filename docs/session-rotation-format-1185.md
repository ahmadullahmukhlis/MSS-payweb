# Validate previous session token before rotation lookup

When issuing a new session, ignore malformed previous cookie values without a database deletion query; valid tokens still rotate only within the authenticated user's scope.
