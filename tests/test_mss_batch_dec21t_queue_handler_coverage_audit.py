from pyweb import queue_handler_registry_audit as m
from types import SimpleNamespace
import pytest
q=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})

def test_handler_count():
    assert m.handler_count(q)==2

def test_handlers_present():
    assert m.handlers_present(q,['a','c'])==('a',)

def test_handlers_all():
    assert m.handlers_all(q,['a','b'])

def test_handlers_any():
    assert m.handlers_any(q,['a','x'])

def test_handler_prefix():
    assert m.handler_prefix(q,'a')==('a',)

def test_handler_coverage_ratio():
    assert m.handler_coverage_ratio(q,['a','c'])==0.5

def test_handler_inventory_diff():
    assert m.handler_inventory_diff(['a','c'],['a','b'])=={'added':('b',),'removed':('c',),'retained':('a',)}

def test_handler_contract_report():
    assert m.handler_contract_report(q,['a','c'])['missing_names']==('c',)

def test_handler_require_exact():
    assert m.handler_require_exact(q,['b','a'])==('a','b')

def test_audit_pages():
    assert _pages()==[{'items':{'x':1},'next_cursor':'x'},{'items':{'y':2},'next_cursor':None}]

def _pages():
    from unittest.mock import patch
    rows=[{'items':{'x':1},'next_cursor':'x'},{'items':{'y':2},'next_cursor':None}]
    with patch.object(m,'audit_page',side_effect=rows): return list(m.audit_pages(q))
