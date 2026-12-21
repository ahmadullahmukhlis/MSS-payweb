import pytest
from pyweb.event_scoped_subscription import (
    Subscription, scoped_subscription_index, scoped_subscription_select,
    scoped_subscription_exclude, scoped_subscription_validate, scoped_subscription_authorize,
    scoped_subscription_run, scoped_subscription_run_authorized, scoped_subscription_priority_range,
    scoped_subscription_missing, scoped_subscription_budget,
)

def sub(event="a", priority=0):
    return Subscription(event, lambda: None, priority=priority)

def test_index():
    assert len(scoped_subscription_index([sub(),sub()])["a"]) == 2

def test_select():
    assert len(scoped_subscription_select([sub(),sub("b")], ["b"])) == 1

def test_exclude():
    assert scoped_subscription_exclude([sub()], ["a"]) == ()

def test_validate():
    with pytest.raises(ValueError):
        scoped_subscription_validate([Subscription("a", None)])

def test_auth():
    with pytest.raises(PermissionError):
        scoped_subscription_authorize([sub()], actor=1, authorize=lambda *_: False)

def test_run_empty():
    from unittest.mock import patch
    from contextlib import nullcontext
    with patch("pyweb.event_scoped_subscription.scoped_subscriptions", return_value=nullcontext()):
        assert scoped_subscription_run(object(), [], lambda: 3) == 3

def test_authorized_no_run():
    with pytest.raises(PermissionError):
        scoped_subscription_run_authorized(None, [sub()], lambda: 3, actor=None, authorize=lambda *_: True)

def test_range():
    assert scoped_subscription_priority_range([sub(priority=2),sub(priority=4)]) == (2,4)

def test_missing():
    assert scoped_subscription_missing([sub()], ["a","b"]) == ("b",)

def test_budget():
    with pytest.raises(ValueError):
        scoped_subscription_budget([sub(),sub()], {"a":1})
