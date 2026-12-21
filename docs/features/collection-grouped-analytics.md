# Add collection grouped analytics

Module: `pyweb.collection_analysis`.

- `count_by(items,key)`
- `sum_by(items,key,value)`
- `average_by(items,key,value)`
- `min_by_group(items,key,value)`
- `max_by_group(items,key,value)`
- `group_transform(items,key,transform)`
- `group_index(items,key,identity)`
- `group_top(items,key,score,*,limit=10)`
- `group_percentages(items,key)`
- `group_merge(left,right)`

Regression tests provide usage examples. CI execution pending.
