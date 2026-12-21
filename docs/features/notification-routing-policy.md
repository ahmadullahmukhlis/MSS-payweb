# Add notification routing policy

Module: `pyweb.notification_channel_routing`.

- `channel_registry(available)`
- `channel_preferences(requested,available,*,disabled=(),required=())`
- `channel_registry_subset(available,names)`
- `channel_registry_merge(*registries)`
- `channel_policy_selection(requested,available,*,actor,recipient,authorize,disabled=())`
- `channel_delivery_plan(requested,available,*,disabled=())`
- `channel_registry_changes(before,after)`
- `channel_fallback(requested,available,*,disabled=())`
- `channel_dispatch_authorized(requested,available,recipient,message,*,actor,authorize,disabled=())`
- `channel_routing_rule(available,*,disabled=())`

Regression tests provide usage examples. CI execution pending.
