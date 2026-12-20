import pytest
from pyweb.validation_date_interval import date_in_interval
def test_interval():
    assert date_in_interval("2026-01-01","2026-01-01")
    assert not date_in_interval("2026-01-01","2026-01-01",inclusive=False)
    assert date_in_interval("2026-02-01",end="2026-03-01")
    assert not date_in_interval("2026-04-01",end="2026-03-01")
    with pytest.raises(ValueError): date_in_interval("2026-02-30")
