from pyweb import billing_tax_quote_adapter as m
import pytest
lines=[m.TaxLine('a',100,'standard'),m.TaxLine('b',50,'zero')]
q=m.quote_tax(lambda *v:{'a':10,'b':0},'USD',lines,jurisdiction='US')

def test_tax_line_inventory():
    assert m.tax_line_inventory(lines)==tuple(lines)

def test_tax_code_breakdown():
    assert m.tax_code_breakdown(q,lines)['standard']['total_minor']==110

def test_tax_require_exempt_codes():
    assert m.tax_require_exempt_codes(q,lines,['zero'])['zero']['tax_minor']==0

def test_tax_line_budget():
    assert m.tax_line_budget(q,{'a':5,'b':0})==('a',)

def test_tax_require_line_budget():
    assert m.tax_require_line_budget(q,{'a':10,'b':0})==q

def test_tax_quote_snapshot():
    assert m.tax_quote_snapshot(q,lines)['lines'][0]['identity']=='a'

def test_tax_quote_snapshot_restore():
    assert m.tax_quote_snapshot_restore(m.tax_quote_snapshot(q,lines))==m.tax_quote_snapshot(q,lines)

def test_tax_quote_snapshot_digest():
    assert len(m.tax_quote_snapshot_digest(m.tax_quote_snapshot(q,lines)))==64

def test_tax_quote_snapshot_verify():
    assert m.tax_quote_snapshot_verify(m.tax_quote_snapshot(q,lines),m.tax_quote_snapshot_digest(m.tax_quote_snapshot(q,lines)))['quote']==q

def test_tax_quote_reconcile():
    assert m.tax_quote_reconcile(m.tax_quote_snapshot(q,lines),m.tax_quote_snapshot(q,lines))['total_delta']==0
