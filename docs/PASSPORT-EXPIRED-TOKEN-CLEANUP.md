# Add bounded expired machine token cleanup

Schedule prune_machine_tokens as internal maintenance. It deletes only expired machine grants in bounded batches, preserves active grants and returns counts without exposing token digests. Expiry remains independently enforced during authentication.
