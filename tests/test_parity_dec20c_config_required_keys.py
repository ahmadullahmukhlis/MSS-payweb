from itertools import repeat
import pytest
from pyweb.config_required_keys import required_keys

def test_required_bounds():
    assert required_keys({"a":0},["a"])=={"a":0}
    with pytest.raises(ValueError):required_keys({"a":1},repeat("a"))
    with pytest.raises(ValueError):required_keys({"a":""},["a"],reject_blank=1)
