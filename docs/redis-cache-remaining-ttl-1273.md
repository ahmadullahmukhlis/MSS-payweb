# Expose Redis cache remaining lifetime

Read Redis PTTL without fetching values. Return seconds, None for absent keys and infinity for persistent keys.
