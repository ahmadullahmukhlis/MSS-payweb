# Implement scoped counting of distinct mapped column combinations

count_distinct_rows counts distinct mapped-column tuples in a scoped subquery using portable SQL DISTINCT, including null tuples. Existing query limits are applied before distinct counting.
