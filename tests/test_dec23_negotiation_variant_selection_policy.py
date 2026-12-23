from decimal import Decimal
import pytest
from fastapi import HTTPException
from pyweb import http_negotiation as n

def test_representation_policy():
    a={"media":"application/json","language":"en","encoding":"identity"}
    b={"media":"text/html","language":"fa","encoding":"gzip"}
    h={"accept":"application/json;q=0.5,text/html","accept-language":"*","accept-encoding":"gzip,identity"}
    assert len(n.bounded_preferences(h["accept"]))==2
    assert n.rejected_media("text/html",["text/html","application/json"])==("application/json",)
    assert n.rejected_languages("en",["en","fa"])==("fa",)
    assert n.rejected_encodings("",["gzip","identity"])==("gzip",)
    assert n.variant_quality(h,a)==Decimal("0.5")
    assert n.rank_variants(h,[a,b])==(b,a)
    assert n.variant_report(h,[a,b])[1]["quality"]==Decimal(1)
    assert n.require_variant(h,[a,b])==b
    assert n.variant_vary([a,b])==("Accept","Accept-Language","Accept-Encoding")
    assert n.negotiate_weighted_variant(h,[a,b],[3,1])==a
    with pytest.raises(ValueError): n.bounded_preferences("a,b",maximum=1)
    with pytest.raises(HTTPException): n.require_variant({"accept":"image/png"},[a,b])
