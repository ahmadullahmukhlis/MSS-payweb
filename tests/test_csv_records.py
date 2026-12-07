import pytest
from pyweb.csv_records import *

def test_read_rows():
    assert read_rows('a,b\n1,2')==[['a','b'],['1','2']]

def test_write_rows():
    assert write_rows([['a,b']])=='"a,b"\r\n'

def test_validate_header():
    assert validate_header(['a'])==('a',)

def test_read_records():
    assert read_records('a,b\n1,2')==[{'a':'1','b':'2'}]

def test_write_records():
    assert write_records([{'a':1}],['a'])=='a\r\n1\r\n'

def test_select_columns():
    assert select_columns([{'a':1,'b':2}],['a'])==[{'a':1}]

def test_rename_columns():
    assert rename_columns([{'a':1}],{'a':'b'})==[{'b':1}]

def test_cast_columns():
    assert cast_columns([{'a':'1'}],{'a':int})==[{'a':1}]

def test_required_columns():
    assert not required_columns([{'a':1}],['b'])

def test_blank_to_none():
    assert blank_to_none([{'a':''}])==[{'a':None}]

def test_spreadsheet_safe():
    assert spreadsheet_safe('=1+1')=="'=1+1"

def test_safe_export():
    assert safe_export([{'a':'=1'}],['a'])=="a\r\n'=1\r\n"
