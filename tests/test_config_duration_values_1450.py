import pytest
from pyweb.config_duration_values import duration_seconds as parse
def test_duration():
    assert parse(0)==0
    assert parse("2m")==120
    assert parse("3h")==10800
    assert parse("1d")==86400
    with pytest.raises(ValueError): parse("999d")
    with pytest.raises(ValueError): parse(True)
