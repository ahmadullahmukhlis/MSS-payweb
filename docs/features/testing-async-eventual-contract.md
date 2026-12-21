# Add testing async eventual contract

API module: `pyweb.testing_eventual_assertions`.

- `assert_eventually_equal_async(read,expected,**options)`
- `assert_eventually_contains_async(read,item,**options)`
- `assert_eventually_count_async(read,count,**options)`
- `assert_eventually_greater_async(read,minimum,**options)`
- `eventually_all_async(assertions,**options)`
- `poll_samples_async(read,count,*,interval=.05)`
- `assert_stable_async(read,expected,count,**options)`
- `assert_monotonic_async(read,count,*,strict=False,**options)`
- `assert_eventually_missing_async(read,item,**options)`
- `assert_eventually_predicate_async(read,predicate,**options)`

See the accompanying regression tests for examples. CI execution required before release.
