from enum import Enum
class E(Enum):
    A='a'
    B='b'
from pyweb.config_enum_values import enum_is_valid, enum_serialize, enum_rule, enum_choice_csv, enum_config_defaults, enum_config_document, enum_config_changes, enum_allowed_rule, enum_value_map, enum_transition

def test_enum_is_valid():
    assert enum_is_valid(E,'a')


def test_enum_serialize():
    assert enum_serialize(E.A)=='a'


def test_enum_rule():
    assert not enum_rule(E)('x')


def test_enum_choice_csv():
    assert enum_choice_csv(E,'a,b')==(E.A,E.B)


def test_enum_config_defaults():
    assert enum_config_defaults({}, {'mode':E},{'mode':'a'})=={'mode':E.A}


def test_enum_config_document():
    assert enum_config_document({'mode':E.A})=={'mode':'a'}


def test_enum_config_changes():
    assert enum_config_changes({'mode':E.A},{'mode':E.B})['changed']=={'mode':('a','b')}


def test_enum_allowed_rule():
    assert not enum_allowed_rule(E,['a'])('b')


def test_enum_value_map():
    assert enum_value_map(E)=={'A':'a','B':'b'}


def test_enum_transition():
    assert enum_transition(E.A,E.B,{E.A:[E.B]}) is E.B
