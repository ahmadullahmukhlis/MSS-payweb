import pytest
from pyweb import billing_tax_quote_ceiling as m
@pytest.fixture
def lines():return (m.TaxLine('one',1000,'standard'),m.TaxLine('two',200,'exempt'))
def provider(currency,lines,jurisdiction):return {'one':100,'two':0}

def test_tax_ceiling_policy(lines):
    assert m.tax_ceiling_policy(maximum_tax_bps=1000)['maximum_tax_minor'] is None

def test_tax_code_policy(lines):
    assert m.tax_code_policy(lines,{'standard':1000,'exempt':0})['exempt']==0

def test_tax_line_caps(lines):
    assert m.tax_line_caps(lines,{'standard':1000,'exempt':0})=={'one':100,'two':0}

def test_tax_ceiling_preflight(lines):
    assert m.tax_ceiling_preflight(lines,maximum_tax_bps=1000)['maximum_tax_minor']==120

def test_tax_ceiling_report(lines):
    q=m.quote_tax(provider,'USD',lines,jurisdiction='test');assert m.tax_ceiling_report(q,lines,maximum_tax_bps=1000)['violations']==()

def test_require_tax_ceiling(lines):
    q=m.quote_tax(provider,'USD',lines,jurisdiction='test')
    with pytest.raises(ValueError):m.require_tax_ceiling(q,lines,maximum_tax_bps=900)

def test_require_tax_code_ceiling(lines):
    q=m.quote_tax(provider,'USD',lines,jurisdiction='test');assert m.require_tax_code_ceiling(q,lines,{'standard':1000,'exempt':0})==q

def test_code_capped_tax_quote(lines):
    assert m.code_capped_tax_quote(provider,'USD',lines,jurisdiction='test',code_limits={'standard':1000,'exempt':0},maximum_tax_bps=1000)['tax_minor']==100

def test_tax_ceiling_headroom(lines):
    q=m.quote_tax(provider,'USD',lines,jurisdiction='test');assert m.tax_ceiling_headroom(q,lines,maximum_tax_bps=1000)==20

def test_tax_quote_within_code_budget(lines):
    q=m.quote_tax(provider,'USD',lines,jurisdiction='test');assert not m.tax_quote_within_code_budget(q,lines,{'standard':900,'exempt':0})
