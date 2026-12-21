# Add smtp recipient retry planning

Module: `pyweb.mail_smtp_result_policy`.

- `smtp_code(value)`
- `smtp_response_category(value)`
- `smtp_recipient_report(responses)`
- `smtp_retry_plan(responses,*,attempt,maximum_attempts=5,base_seconds=30,cap_seconds=3600)`
- `smtp_delivery_complete(responses)`
- `smtp_require_accepted(responses)`
- `smtp_merge_retry_results(previous,current)`
- `smtp_refusal_codes(refusals)`
- `smtp_sendmail_outcomes(recipients,refusals)`
- `smtp_outcome_counts(responses)`

Regression tests provide usage examples. CI execution pending.
