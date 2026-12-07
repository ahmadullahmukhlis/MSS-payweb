# query-projections

Opt-in APIs in `pyweb.query_projections`.

Explicit projection helpers. Group aggregates omit ordering; do not use pre-paginated queries when full-population aggregates are required.

- `project`: `project(q.order_by('id'),'id')==[{'id':1},{'id':2}]`
- `pairs`: `pairs(q.order_by('id'),'id','amount')==[(1,10),(2,20)]`
- `keyed_values`: `keyed_values(q,'id','amount')=={1:10,2:20}`
- `grouped_count`: `dict(grouped_count(q,'kind'))=={'a':2}`
- `grouped_sum`: `dict(grouped_sum(q,'kind','amount'))=={'a':30}`
- `grouped_avg`: `dict(grouped_avg(q,'kind','amount'))=={'a':15}`
- `grouped_min`: `dict(grouped_min(q,'kind','amount'))=={'a':10}`
- `grouped_max`: `dict(grouped_max(q,'kind','amount'))=={'a':20}`
- `distinct_count`: `distinct_count(q,'kind')==1`
- `null_count`: `null_count(q,'amount')==0`
- `nonnull_count`: `nonnull_count(q,'amount')==2`
- `column_range`: `column_range(q,'amount')==(10,20)`

Run `python -m pytest -q tests/test_query_projections.py`.
