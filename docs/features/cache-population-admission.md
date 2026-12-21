# Add cache population admission

Module: `pyweb.cache_selective_population`.

- `ttl_ceiling(policy,maximum)`
- `ttl_floor(policy,minimum)`
- `ttl_if_key(predicate,ttl)`
- `ttl_first(*policies)`
- `ttl_size_limit(policy,measure,maximum)`
- `population_validate(result)`
- `population_merge(*results)`
- `population_project(result,keys)`
- `population_batches(cache,keys,loader,ttl_for,*,batch_size=100,maximum=1000)`
- `population_admission_report(result)`

Regression tests provide usage examples. CI execution pending.
