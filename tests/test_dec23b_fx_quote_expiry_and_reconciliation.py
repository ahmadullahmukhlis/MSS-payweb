from pyweb.billing_currency_conversion_quote import *
def quote(): return conversion_quote(100,"2",source_digits=2,target_digits=2)

def test_quote_with_expiry():
    assert quote_with_expiry(quote(),1,5)["expires_at"]==5

def test_quote_is_valid_at():
    assert not quote_is_valid_at(quote_with_expiry(quote(),1,5),5)

def test_quote_require_valid_at():
    assert quote_require_valid_at(quote_with_expiry(quote(),1,5),2)==quote()

def test_quote_fee_target():
    assert quote_fee_target(quote(),5)=={"gross":200,"fee":5,"net":195}

def test_quote_fee_basis_points():
    assert quote_fee_basis_points(quote(),500)["fee"]==10

def test_quote_reconcile():
    assert quote_reconcile(quote(),201,tolerance=1)["matched"]

def test_quote_require_reconciled():
    assert quote_require_reconciled(quote(),200)["difference"]==0

def test_quote_digest():
    assert len(quote_digest(quote()))==64

def test_quote_verify_digest():
    assert quote_verify_digest(quote(),quote_digest(quote()))==quote()

def test_quote_best_target():
    assert quote_best_target([quote(),conversion_quote(100,"3",source_digits=2,target_digits=2)])["target_minor"]==300
