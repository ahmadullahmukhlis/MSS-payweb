from pyweb.config_enum_values import enum_members, enum_choices, enum_names, parse_enum, enum_batch, enum_or_default, enum_fields, enum_require, enum_alias_map, enum_document

from enum import Enum
class E(Enum):
    A='a'
    B='b'

def test_enum_members():
    assert tuple(enum_members(E))==('A','B')


def test_enum_choices():
    assert enum_choices(E)==('a','b')


def test_enum_names():
    assert enum_names(E)==('A','B')


def test_parse_enum():
    assert parse_enum(E,'A',by='name') is E.A


def test_enum_batch():
    assert enum_batch(E,['a','b'])==(E.A,E.B)


def test_enum_or_default():
    assert enum_or_default(E,None,'a') is E.A


def test_enum_fields():
    assert enum_fields({'mode':'a'},{'mode':E})=={'mode':E.A}


def test_enum_require():
    assert enum_require(E,'a',['a']) is E.A


def test_enum_alias_map():
    assert enum_alias_map(E,{'legacy':'A'},'legacy') is E.A


def test_enum_document():
    assert enum_document(E)[0]=={'name':'A','value':'a','aliases':()}
