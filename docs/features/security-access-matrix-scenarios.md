# Add security access matrix scenarios

API module: `pyweb.security_authorization_regression_matrix`.

- `access_case(method,path,status,*,headers=None,body=None)`
- `guest_cases(routes,*,status=401)`
- `principal_cases(routes,headers,*,status=200)`
- `ownership_cases(method,own,other,headers,*,allowed=200,denied=403)`
- `method_cases(path,methods,*,status=405,headers=None)`
- `matrix_merge(*groups)`
- `matrix_status_counts(cases)`
- `matrix_coverage(cases,routes)`
- `assert_matrix_no_store(client,cases)`
- `matrix_report(client,cases)`

See regression tests for usage. CI execution pending.
