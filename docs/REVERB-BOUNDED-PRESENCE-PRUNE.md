# Bounded presence retention

Call `prune_presence(service, limit=250)` from internal maintenance. It selects at most one bounded batch of expired memberships and rechecks expiry in the delete predicate, so a concurrently renewed membership is not deliberately removed on the basis of a stale selection. Channel and connection jointly identify records. The returned `more` flag indicates additional candidates at selection time; concurrent changes can alter subsequent batches. Keep cleanup off public routes. Real database concurrency testing remains required.
