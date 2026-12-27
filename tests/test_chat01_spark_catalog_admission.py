from itertools import repeat
import pytest
from pyweb.billing_advanced import StripeBilling
from pyweb.spark_entitlements import SaaSPlans

def billing():
    return object.__new__(StripeBilling)

@pytest.mark.parametrize("catalog", [[], {}, {"price_test": "read"}, {"price_test": repeat("read")}, {"price_test": ["read", "read"]}, {"price_test": [[]]}])
def test_invalid_catalog(catalog):
    with pytest.raises(ValueError):
        SaaSPlans(billing(), catalog)
