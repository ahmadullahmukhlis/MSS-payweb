import pytest
from pyweb.billing_fx_quote_lifetime import *
Q=FXQuote("USD","EUR","1.2",10,20)
K=b"x"*32

def test_key():
    with pytest.raises(ValueError):quote_signing_key(b"x")
def test_context():
    with pytest.raises(ValueError):quote_context("")
def test_payload():assert b'"version":1' in quote_signed_payload(Q,"a")
def test_signature():assert quote_signature(Q,"a",K)!=quote_signature(Q,"b",K)
def test_document():assert set(quote_signed_document(Q,"a",K))=={"context","quote","signature"}
def test_verify():
    d=quote_signed_document(Q,"a",K);assert quote_verify_document(d,"a",K)==Q
    d["quote"]["rate"]="2"
    with pytest.raises(ValueError):quote_verify_document(d,"a",K)
def test_expired():
    with pytest.raises(ValueError):quote_verify_active(quote_signed_document(Q,"a",K),"a",K,20)
def test_convert():assert convert_signed_quote(quote_signed_document(Q,"a",K),"a",K,100,source="USD",target="EUR",now=11)==120
def test_batch():assert signed_quote_batch(quote_signed_document(Q,"a",K),"a",K,[100,200],source="USD",target="EUR",now=11)==(120,240)
def test_preview_denied():
    with pytest.raises(PermissionError):signed_quote_preview({}, "a",K,100,now=11,actor=1,authorize=lambda *_:False)
