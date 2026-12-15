# Implement escaped literal prefix and suffix query filters

Query.where_starts_with and where_ends_with use mapped-column validation and SQLAlchemy literal escaping, so percent and underscore characters in user input are not interpreted as wildcards.
