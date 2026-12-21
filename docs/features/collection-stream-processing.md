# Add collection stream processing

Module: `pyweb.collection_windows`.

- `batch_exact(items,size)`
- `batch_padded(items,size,*,fill=None)`
- `window_transform(items,size,callback,*,stride=1,partial=False)`
- `window_sum(items,size,*,stride=1,partial=False)`
- `window_average(items,size,*,stride=1,partial=False)`
- `split_at(items,count)`
- `take_every(items,step,*,offset=0)`
- `batch_indexed(items,size,*,start=0)`
- `stream_zip_longest(*sources,fill=None)`
- `bounded_collect(items,*,maximum=10000)`

Regression tests provide usage examples. CI execution pending.
