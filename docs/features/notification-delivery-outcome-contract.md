# Add notification delivery outcome contract

Module: `pyweb.notification_delivery_fanout`.

- `delivery_inventory(results)`
- `delivery_documents(results)`
- `delivery_from_documents(rows)`
- `delivery_acceptance_ratio(results)`
- `delivery_failed_by_type(results,error_types)`
- `delivery_retry_plan(results,*,attempt,maximum_attempts=3,retry_types=())`
- `delivery_merge_checked(previous,current)`
- `delivery_retry_selected(channels,recipient,message,previous,*,attempt,maximum_attempts=3,retry_types=())`
- `delivery_required_status(results,required)`
- `delivery_report_checked(results)`

Regression tests provide usage examples. CI execution pending.
