# Implement bounded namespace-specific database cache cleanup

DatabaseCache.prune_namespace removes a bounded batch of expired rows from a literal namespace prefix. Namespace names must not contain colons for this operation; applications must reserve disjoint namespace prefixes. The existing global prune is unchanged.
