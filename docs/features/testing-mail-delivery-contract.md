# Add testing mail delivery contract

Module: `pyweb.testing_mail_privacy_assertions`.

- `mail_recipient_counts(mailer)`
- `mail_subject_counts(mailer)`
- `assert_mail_recipients(mailer,expected)`
- `assert_mail_sender(mailer,sender)`
- `assert_mail_body_contains(mailer,recipient,marker)`
- `assert_mail_no_duplicates(mailer)`
- `assert_mail_budget(mailer,*,maximum_messages=100,maximum_bytes=1048576)`
- `assert_mail_after(mailer,checkpoint,expected)`
- `mail_privacy_gate(mailer,forbidden,*,maximum_messages=100)`
- `mail_delivery_summary(mailer)`

Regression tests provide usage examples. CI execution pending.
