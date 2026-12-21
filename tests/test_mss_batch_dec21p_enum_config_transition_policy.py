from pyweb import config_enum_values as m
from enum import Enum
import pytest
class State(Enum):
    NEW='new'
    READY='ready'
    DONE='done'
    FINISHED='done'
graph={State.NEW:(State.READY,),State.READY:(State.DONE,),State.DONE:()}

def test_enum_transition_targets():
    assert m.enum_transition_targets(State.NEW,graph)==(State.READY,)

def test_enum_can_transition():
    assert m.enum_can_transition(State.NEW,State.READY,graph) and not m.enum_can_transition(State.NEW,State.DONE,graph)

def test_enum_transition_path():
    assert m.enum_transition_path(State.NEW,[State.READY,State.DONE],graph) is State.DONE

def test_enum_terminal_members():
    assert m.enum_terminal_members(State,graph)==(State.DONE,)

def test_enum_transition_sources():
    assert m.enum_transition_sources(State.DONE,graph)==(State.READY,)

def test_enum_aliases_for():
    assert m.enum_aliases_for(State.DONE)==('FINISHED',)

def test_enum_canonical_name():
    assert m.enum_canonical_name(State,'FINISHED')=='DONE'

def test_enum_batch_serialize():
    assert m.enum_batch_serialize([State.NEW,State.DONE])==('new','done')

def test_enum_transition_report():
    assert m.enum_transition_report(State.DONE,graph)=={'current':'DONE','targets':(),'terminal':True}

def test_enum_reachable_members():
    assert m.enum_reachable_members(State.NEW,graph)==(State.READY,State.DONE)
