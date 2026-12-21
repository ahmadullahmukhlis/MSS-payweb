# Add mail recipient delivery plan

API: `pyweb.mail_recipient_batch_plan`.

- `recipient_inventory(recipients,*,maximum=10000,exclude=())`
- `recipient_domain_counts(recipients,**options)`
- `recipient_domain_filter(recipients,domains,**options)`
- `recipient_batch_report(recipients,*,size=50,maximum=10000,exclude=())`
- `recipient_domain_batches(recipients,*,size=50,maximum=10000)`
- `recipient_changes(before,after)`
- `recipient_intersection(left,right)`
- `recipient_require_nonempty(recipients,**options)`
- `recipient_limit_per_domain(recipients,*,limit,maximum=10000)`
- `recipient_authorized_batches(recipients,*,authorize,size=50,maximum=10000)`

Usage examples in regression tests. CI not verified.
