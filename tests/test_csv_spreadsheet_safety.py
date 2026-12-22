from pyweb.csv_spreadsheet_safety import *

def test_cell_risky():
    assert cell_risky('  =1') == True


def test_safe_cell():
    assert safe_cell('=1') == "'=1"


def test_safe_row():
    assert safe_row(['=1',2]) == ["'=1",2]


def test_safe_rows():
    assert list(safe_rows([['=1']])) == [["'=1"]]


def test_risky_columns():
    assert risky_columns(['ok','@x']) == [1]


def test_risky_count():
    assert risky_count([['=1'],['ok']]) == 1


def test_safe_mapping():
    assert safe_mapping({'x':'=1'}) == {'x':"'=1"}


def test_safe_csv():
    assert safe_csv([['=1','a,b']]) == "'=1,\"a,b\"\r\n"


def test_safe_dict_csv():
    assert safe_dict_csv([{'x':'=1'}],['x']) == "x\r\n'=1\r\n"


def test_reject_risky_row():
    assert reject_risky_row(['ok',2]) == ['ok',2]
