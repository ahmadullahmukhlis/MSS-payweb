import pytest
from datetime import date,timedelta
from pyweb.billing_invoice_aging_report import aging_account_summary
NOW=date(2026,12,20)
def row(i="a",account="x",currency="USD",days=0,amount=100):
    return dict(id=i,account=account,currency=currency,due=NOW-timedelta(days=days),outstanding_minor=amount)
def report(rows,**kw): return aging_account_summary(rows,as_of=NOW,**kw)
def test_account_total(): assert report([row(),row("b")])["accounts"]["x"]["USD"]["current"]==200
def test_accounts_separate(): assert set(report([row(),row("b",account="y")])["accounts"])=={"x","y"}
def test_currency_separate(): assert set(report([row(),row("b",currency="EUR")])["accounts"]["x"])=={"USD","EUR"}
def test_aging_bucket(): assert report([row(days=31)])["accounts"]["x"]["USD"]["31_60"]==100
def test_global_total(): assert report([row(),row("b",account="y")])["currencies"]["USD"]["current"]==200
def test_paid_omitted(): assert report([row(amount=0)])["accounts"]=={}
def test_empty(): assert report([])=={"currencies":{},"accounts":{}}
def test_duplicate_cross_account():
    with pytest.raises(ValueError): report([row(),row(account="y")])
def test_blank_account():
    with pytest.raises(ValueError): report([row(account=" ")])
def test_inventory_limit():
    with pytest.raises(ValueError): report([row(),row("b")],maximum=1)
