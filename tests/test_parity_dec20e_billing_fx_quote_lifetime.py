import pytest
from pyweb.billing_fx_quote_lifetime import FXQuote,convert_quote_batch

def test_batch_fx():
    quote=FXQuote("USD","EUR","2",10,20)
    args=dict(source="USD",target="EUR",now=15)
    assert convert_quote_batch(quote,[100,200],**args)==(200,400)
    with pytest.raises(ValueError):convert_quote_batch(quote,[100,200],max_total_minor=500,**args)
