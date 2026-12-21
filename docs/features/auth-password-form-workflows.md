# Add auth password form workflows

Module: `pyweb.auth_password_confirmation_pair`.

- `password_pair_from_form(data,*,field='password',confirmation_field='password_confirmation',policy=None,blocklist=None)`
- `password_pair_matches(password,confirmation,*,policy=None)`
- `password_form_errors(data,**options)`
- `password_form_without_secrets(data,*,field='password',confirmation_field='password_confirmation')`
- `password_pair_hash(data,hasher,**options)`
- `password_change_form(data,verify_current,*,current_field='current_password',**options)`
- `password_pair_rule(**options)`
- `password_reset_apply(data,consume,hasher,*,token_field='token',**options)`
- `password_change_apply(data,verify_current,hasher,save,**options)`
- `password_confirmation_dependency(*,policy=None,blocklist=None)`

Regression tests provide usage examples. CI execution pending.
