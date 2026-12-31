import pytest
from pyweb.redis_broadcast import _timeout


@pytest.mark.parametrize("value", [10**500, -10**500, float("inf"), float("nan"), True, 31])
def test_invalid_timeout_is_validation_error(value):
    with pytest.raises(ValueError):
        _timeout(value)


@pytest.mark.parametrize("value", [0, 0.5, 30])
def test_valid_timeout(value):
    assert _timeout(value) == value
