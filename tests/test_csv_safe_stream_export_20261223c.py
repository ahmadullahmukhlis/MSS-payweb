import pytest
from pyweb import csv_spreadsheet_safety as m

def test_risky_fields():
    assert m.risky_fields({'x':'=1','y':2})==('x',)

def test_require_safe_mapping():
    with pytest.raises(ValueError):m.require_safe_mapping({'x':'=1'})

def test_audit_rows():
    assert m.audit_rows([['x'],['=1','@a']])=={1:(0,1)}

def test_safe_csv_stream():
    assert b''.join(m.safe_csv_stream([['=1']]))==b"'=1\r\n"

def test_safe_csv_bytes():
    with pytest.raises(ValueError):m.safe_csv_bytes([['abc']],maximum=2)

def test_safe_dict_stream():
    assert b''.join(m.safe_dict_stream([{'x':'=1'}],['x']))==b"x\r\n'=1\r\n"

def test_safe_csv_response():
    assert m.safe_csv_response([], 'report.csv').headers['content-disposition']=='attachment; filename="report.csv"'

def test_safe_csv_write():
    import io
    out=io.BytesIO();assert m.safe_csv_write(out,[['x']])==3

def test_reject_risky_rows():
    with pytest.raises(ValueError):list(m.reject_risky_rows([['x'],['+1']]))

def test_safe_export_report():
    assert m.safe_export_report([['=1']])=={'rows':1,'sanitized_cells':1,'bytes':5}
