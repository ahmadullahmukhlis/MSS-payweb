# Add database query observation gates

Module: `pyweb.database_query_budget`.

- `assert_query_at_most(stats,maximum)`
- `assert_query_at_least(stats,minimum)`
- `assert_query_range(stats,minimum,maximum)`
- `query_category_counts(stats)`
- `assert_query_categories(stats,expected)`
- `query_budget_utilization(stats,maximum)`
- `query_budget_observed(connection,maximum,callback)`
- `query_category_budget(connection,limits,*,maximum=10000)`
- `query_budget_compare(previous,current)`
- `query_budget_gate(connection,maximum,callback)`

Regression tests provide usage examples. CI execution pending.
