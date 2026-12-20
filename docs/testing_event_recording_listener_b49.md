# Add defensive event snapshots and ordered emission assertions

Existing API enhancement for test environments.

```python
recorder.assert_order(['order.created','order.paid'])
```

## Regression contracts
1. capture
2. defensive snapshot
3. input copy
4. order
5. wrong order
6. reset
7. limit
8. zero count
9. invalid count
10. invalid sequence

Run `pytest tests/test_testing_event_recording_listener.py tests/test_testing_event_recording_listener_b49.py`.
