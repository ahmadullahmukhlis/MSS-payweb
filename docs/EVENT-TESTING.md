# event-testing

Opt-in APIs in `pyweb.event_testing`.

In-memory test recorder; explicitly connect to event listeners in tests. Not thread-safe and does not automatically intercept framework events.

- `record`: `r.record('b',2) is None and r.count('b')==1`
- `all`: `len(r.all())==1`
- `named`: `r.named('a')[0].name=='a'`
- `count`: `r.count('a')==1`
- `names`: `r.names()==['a']`
- `payloads`: `r.payloads('a')==[1]`
- `clear`: `r.clear() is None and r.all()==()`
- `assert_dispatched`: `r.assert_dispatched('a') is None`
- `assert_not_dispatched`: `r.assert_not_dispatched('b') is None`
- `assert_count`: `r.assert_count('a',1) is None`
- `assert_order`: `r.record('b') is None and r.assert_order('a','b') is None`
- `assert_payload`: `r.assert_payload('a',lambda v:v==1) is None`

Run `python -m pytest -q tests/test_event_testing.py`.
