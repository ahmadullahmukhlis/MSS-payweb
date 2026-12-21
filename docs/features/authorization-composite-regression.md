# Add authorization composite regression

API module: `pyweb.security_authorization_policy_composition`.

- `strict_policy(policy)`
- `threshold_policy(minimum,*policies)`
- `denial_overrides(grant,*denials)`
- `policy_for_subject(subject,policy)`
- `policy_map(policies,selector)`
- `policy_report(policies,*args,**kwargs)`
- `require_policy_result(policy,*args,**kwargs)`
- `policy_with_context(policy,context)`
- `policy_assertion(policy,expected,*args,**kwargs)`
- `strict_policy_dependency(policy)`

See regression tests for usage. CI execution pending.
