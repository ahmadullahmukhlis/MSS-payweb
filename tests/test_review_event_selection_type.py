import pytest
from pyweb.event_scoped_subscription import scoped_subscription_select

@pytest.mark.parametrize("events", [None, 2, {"event":True}])
def test_invalid_event_selection(events):
    with pytest.raises(ValueError):scoped_subscription_select([],events)
