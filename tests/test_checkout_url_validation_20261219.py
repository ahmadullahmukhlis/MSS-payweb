import pytest
from pyweb import billing_provider_checkout_url_policy as m
def result():return {"id":"cs_test_abc","url":"https://checkout.stripe.com/c/pay/cs_test_abc#fragment"}
class Checkout:
    def create(self,*a,**k):return result()
    def cancel(self,*a,**k):return "cancelled"

def test_validate_session_id():
    with pytest.raises(ValueError):m.validate_session_id("cs_../")

def test_checkout_origin():
    with pytest.raises(ValueError):m.checkout_origin("https://checkout.stripe.com.evil.com/")

def test_strict_checkout():
    assert m.strict_checkout(result())==result()

def test_checkout_report():
    assert m.checkout_report(result())=={"valid":True,"origin":"https://checkout.stripe.com"}

def test_require_checkout_identity():
    with pytest.raises(ValueError):m.require_checkout_identity(result(),"cs_other")

def test_checkout_redirect():
    assert m.checkout_redirect(result()).status_code==303

def test_checkout_json():
    assert m.checkout_json(result()).headers["cache-control"]=="no-store"

def test_StrictCheckout():
    assert m.StrictCheckout(Checkout()).create()==result()

def test_validate_many():
    with pytest.raises(ValueError):m.validate_many([result(),result()])

def test_checkout_origin_report():
    assert m.checkout_origin_report([result()])["count"]==1
