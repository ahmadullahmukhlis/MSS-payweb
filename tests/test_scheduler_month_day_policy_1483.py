import pytest
from datetime import date
from pyweb.scheduler_month_day_policy import monthly_date
def test_month():
    assert monthly_date(2024,2,29)==date(2024,2,29)
    assert monthly_date(2025,2,29) is None
    assert monthly_date(2025,2,31,missing="last")==date(2025,2,28)
    assert monthly_date(2025,4,1)==date(2025,4,1)
    with pytest.raises(ValueError): monthly_date(2025,4,0)
