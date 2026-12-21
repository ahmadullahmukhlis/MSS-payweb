# Add cache version rollout

Module: `pyweb.cache_versioned_keys`.

- `version_chain(cache,versions)`
- `version_lookup(cache,key,versions,default=None)`
- `version_promote(cache,key,versions,*,ttl=60)`
- `version_inventory(cache,keys,versions)`
- `version_missing(cache,keys,versions)`
- `version_compare(cache,keys,left,right)`
- `version_promotion_plan(cache,keys,previous)`
- `version_promote_many(cache,keys,previous,*,ttl=60)`
- `version_invalidate_many(cache,keys,versions,*,confirmed=False)`
- `version_rollout_report(cache,keys,previous)`

Regression tests provide usage examples. CI execution pending.
