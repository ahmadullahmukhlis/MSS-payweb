import pytest
from pyweb.horizon_due_age import due_age_histogram
@pytest.mark.parametrize("values",[[],[0],[101],[True],[50,50]])
def test_percentile_validation(values):
    with pytest.raises(ValueError):due_age_histogram(None,None,[],None,percentiles=values)
