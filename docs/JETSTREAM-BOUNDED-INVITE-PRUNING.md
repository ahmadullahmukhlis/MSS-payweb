# Add bounded expiration cleanup for team invitations

Run prune_invites from internal scheduled maintenance, not a public endpoint. It removes expired invitations in bounded batches, rechecking expiry at deletion. It never returns token digests and does not change memberships.
