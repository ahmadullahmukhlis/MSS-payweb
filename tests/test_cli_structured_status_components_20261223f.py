import pytest
from io import StringIO
from pyweb import cli_components as m

def test_terminal_text():
    assert m.terminal_text('a\x1b\u202eb')=='a  b'

def test_key_value_rows():
    assert m.key_value_rows({'Count':2})==(('Count','2'),)

def test_key_value_table():
    out=StringIO();m.key_value_table({'Count':2},stream=out);assert 'Count' in out.getvalue()

def test_checklist_rows():
    assert m.checklist_rows({'db':False})==(('db','FAIL'),)

def test_checklist():
    out=StringIO();assert m.checklist({'db':False},stream=out) is False

def test_checklist_require():
    with pytest.raises(RuntimeError):m.checklist_require({'db':False},stream=StringIO())

def test_bullet_list():
    out=StringIO();assert m.bullet_list(['one'],ordered=True,stream=out)==1 and out.getvalue()=='1. one\n'

def test_operation_result():
    assert m.operation_result('Build',success=True,details={'Files':3})['details']=={'Files':'3'}

def test_show_operation_result():
    assert m.show_operation_result(m.operation_result('Build',success=False),stream=StringIO(),as_json=True)==1

def test_run_confirmed_operation():
    from unittest.mock import Mock
    operation=Mock();assert m.run_confirmed_operation('Clear',operation,prompts=Mock(interactive=False))['executed'] is False
    operation.assert_not_called()
