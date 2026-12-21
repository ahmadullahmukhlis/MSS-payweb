# Add event pattern subscription router

Module: `pyweb.event_subscription_patterns`.

- `subscription_inventory(patterns)`
- `subscription_specificity(pattern)`
- `ordered_subscriptions(patterns,event)`
- `best_subscription(patterns,event)`
- `subscription_covers(broad,narrow)`
- `subscription_overlap(left,right)`
- `subscription_redundancies(patterns)`
- `subscription_changes(before,after)`
- `subscription_route(registry,event)`
- `dispatch_matching(registry,event,payload)`

Regression tests provide usage examples. CI execution pending.
