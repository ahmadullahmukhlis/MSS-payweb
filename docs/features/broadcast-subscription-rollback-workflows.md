# Add broadcast subscription rollback workflows

Module: `pyweb.broadcast_batch_channel_admission`.

- `subscription_plan(policy,user,current,requested,*,maximum=32)`
- `subscription_plan_size(plan)`
- `subscription_apply(policy,user,current,requested,subscribe,unsubscribe,*,maximum=32)`
- `subscription_remove(current,removed,*,maximum=32)`
- `subscription_replace(policy,user,current,old,new,*,maximum=32)`
- `subscription_groups(policy,user,groups,*,maximum=32)`
- `subscription_reconcile(policy,user,current,unsubscribe,*,maximum=32)`
- `subscription_required(policy,user,current,required,*,maximum=32)`
- `subscription_available(policy,user,current,candidates,*,maximum=32)`
- `subscription_policy_report(policy,user,current,requested,*,maximum=32)`

Regression tests provide usage examples. CI execution pending.
