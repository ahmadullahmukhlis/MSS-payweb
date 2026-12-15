# Add bounded expired session cleanup

Sessions.prune_batch deletes at most 500 expired rows, rechecking expiry in the deletion predicate and returning only aggregate counts.
