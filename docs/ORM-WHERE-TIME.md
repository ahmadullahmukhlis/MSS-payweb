# Implement Laravel-style time-of-day ORM filtering

Query.where_time accepts a naive time; Time columns use equality and DateTime columns use dialect-aware whole-second extraction. Subsecond DateTime matching is not supported.
