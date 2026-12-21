# Add queue delay policy composition

Module: `pyweb.queue_named_delay_policy`.

- `validated_delay(rule)`
- `delay_intersection(left,right)`
- `delay_document(rule)`
- `delay_from_document(row)`
- `delay_permits(rule,seconds)`
- `delay_at(rule,target,*,now)`
- `delay_registry(documents)`
- `delay_restrict(rules,restrictions)`
- `delay_plan(rules,requests)`
- `dispatch_at(admission,actor,name,target,*,now,payload=None,session=None)`

Regression tests provide usage examples. CI execution pending.
