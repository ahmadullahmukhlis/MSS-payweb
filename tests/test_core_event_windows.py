import pytest
from pyweb.event_testing import EventRecorder


def recorder():
    clock = iter([1, 2, 4, 8])
    r = EventRecorder(clock=lambda: next(clock), copy_payload=True)
    for name in ("before", "job", "job", "after"):
        r.record(name, {"name": name})
    return r


def test_window():
    r = recorder()
    assert len(r.window(1, 3)) == 2
    r.window(1, 3)[0].payload.clear()
    assert r.window(1, 3)[0].payload == {"name":"job"}
    with pytest.raises(ValueError):
        r.window(3, 1)


def test_window_sequence():
    r = recorder()
    r.assert_window_sequence(1, 3, "job", "job")
    with pytest.raises(AssertionError):
        r.assert_window_sequence(1, 3, "job")


def test_window_counts():
    r = recorder()
    r.assert_window_counts(1, 3, {"job":2})
    with pytest.raises(AssertionError):
        r.assert_window_counts(1, 3, {"before":1})


def test_window_payload():
    r = recorder()
    r.assert_window_payload(1, 3, "job", lambda v:v["name"]=="job")
    with pytest.raises(AssertionError):
        r.assert_window_payload(1, 3, "before", lambda v:True)


def test_window_duration():
    r = recorder()
    r.assert_window_duration(1, 3, 2)
    with pytest.raises(AssertionError):
        r.assert_window_duration(1, 3, 1)
