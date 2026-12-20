import pytest
from pyweb import billing_provider_price_catalog as m
from types import SimpleNamespace
from unittest.mock import patch
def catalog():return m.PriceCatalog(SimpleNamespace(prices={"basic":"price_a","pro":"price_b"}))
def row(plan):return {"plan":plan,"currency":"usd","amount_minor":100 if plan=="basic" else 200,"interval":"month"}

def test_plan_names():
    assert catalog().plan_names()==("basic","pro")

def test_has_plan():
    assert not catalog().has_plan("missing")

def test_price_identity():
    assert catalog().price_identity("basic")=="price_a"

def test_plan_selection():
    with pytest.raises(ValueError):
        catalog().plan_selection(["basic","basic"])

def test_inspect_many():
    c=catalog()
    with patch.object(c,"inspect",side_effect=row):assert len(c.inspect_many(["basic","pro"]))==2

def test_currency_prices():
    c=catalog()
    with patch.object(c,"inspect",side_effect=row):assert len(c.currency_prices(["basic"],"usd"))==1

def test_recurring_prices():
    c=catalog()
    with patch.object(c,"inspect",side_effect=row):assert len(c.recurring_prices(["basic"],"month"))==1

def test_one_time_prices():
    c=catalog()
    with patch.object(c,"inspect",return_value={**row("basic"),"interval":None}):assert len(c.one_time_prices(["basic"]))==1

def test_require_price():
    c=catalog()
    with patch.object(c,"inspect",side_effect=row):assert c.require_price("basic",currency="usd",amount_minor=100)["plan"]=="basic"

def test_catalog_report():
    c=catalog()
    with patch.object(c,"inspect",side_effect=row):assert c.catalog_report(["basic","pro"])["currencies"]==("usd",)
