import pytest
from itertools import repeat
from pyweb.event_listener_priorities import PriorityEvents
from pyweb.event_scoped_subscription import (
    Subscription, scoped_subscriptions, scoped_subscription_validate,
    scoped_subscription_select, scoped_subscription_exclude,
)


def noop(value):
    return value


def test_capacity_preflight():
    bus = PriorityEvents(maximum=2)
    token = bus.listen("existing", noop)
    with pytest.raises(ValueError):
        with scoped_subscriptions(bus, [Subscription("a", noop), Subscription("b", noop)]):
            pytest.fail("unexpected scope")
    assert bus.count() == 1
    assert bus.listen("next", noop) == token + 1


def test_registration_validation():
    bus = PriorityEvents()
    with pytest.raises(ValueError):
        with scoped_subscriptions(bus, [Subscription("a", noop), Subscription("b", noop, 2**31)]):
            pytest.fail("unexpected scope")
    assert bus.listen("next", noop) == 1


def test_validate_preserves_order():
    rows = [Subscription(e, noop) for e in ("a","b","a")]
    assert scoped_subscription_validate(rows) == tuple(rows)


def test_selection_preserves_order_and_bounds():
    rows = [Subscription(e, noop) for e in ("a","b","a","c")]
    assert scoped_subscription_select(rows, ["a","b"]) == tuple(rows[:3])
    assert scoped_subscription_exclude(rows, ["c"]) == tuple(rows[:3])
    with pytest.raises(ValueError):
        scoped_subscription_select(rows, repeat("a"), maximum=4)


def test_scope_cleanup_preserves_other_listeners():
    bus = PriorityEvents()
    original = bus.listen("a", noop)
    with pytest.raises(RuntimeError):
        with scoped_subscriptions(bus, [Subscription("a", noop)]) as tokens:
            assert bus.count() == 2
            raise RuntimeError("failure")
    assert bus.has_token(original)
    assert not bus.has_token(tokens[0])
