import pytest
from pyweb.services import Events


def test_selected_listener_counts():
    events = Events()
    events.listen("a", lambda payload: None)
    events.listen("a", lambda payload: None)
    assert events.selected_listener_counts(["missing", "a"]) == {"missing": 0, "a": 2}
    assert list(events.selected_listener_counts(["missing", "a"])) == ["missing", "a"]
    assert events.selected_listener_counts([]) == {}
    with pytest.raises(ValueError):
        events.selected_listener_counts(["a", "a"])
