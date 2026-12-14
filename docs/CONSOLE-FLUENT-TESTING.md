# Console command testing

Console.capture returns a CommandResult with chainable assertions:

```python
console.capture('report:send', ['--dry-run']).assert_success().assert_output('Prepared').assert_no_output(stderr=True)
```

Use assert_exit_code for exact status, assert_failure for any nonzero status, assert_output for substring or exact matching, assert_missing_output for forbidden text, and assert_no_output for an empty channel. Pass stderr=True to inspect stderr. Failed output assertions intentionally avoid printing captured content. Existing result fields remain available. Like Console.capture itself, these are intended for synchronous isolated tests; process-wide stdout redirection is not thread-isolated.
