import pytest
from pyweb.billing_provider_checkout_url_policy import validate_checkout
def test_url():
    assert validate_checkout({"id":"cs_test_1","url":"https://checkout.stripe.com/c/pay/test"})["id"]=="cs_test_1"
    for url in ("https://checkout.stripe.com.evil.test","http://checkout.stripe.com","https://checkout.stripe.com@evil.test"):
        with pytest.raises(ValueError):validate_checkout({"id":"cs_test_1","url":url})
