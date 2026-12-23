import pytest
from pyweb import nova_bulk_actions as m
from pydantic import BaseModel
from unittest.mock import Mock
class Input(BaseModel):amount:int
@pytest.fixture
def service():
    service=Mock(spec=m.RecordActions)
    service.actions={('items','edit'):Mock(schema=Input)}
    return service

def test_bulk_identities(service):
    assert m.bulk_identities([2,1])==(1,2)

def test_bulk_action_definition(service):
    with pytest.raises(m.HTTPException):m.bulk_action_definition(service,'items','unknown')

def test_bulk_action_payload(service):
    assert m.bulk_action_payload(service,'items','edit',{'amount':2})=={'amount':2}

def test_bulk_action_plan(service):
    assert m.bulk_action_plan(service,'items','edit',[2,1],{'amount':1})['identities']==(1,2)

def test_bulk_plan_digest(service):
    assert len(m.bulk_plan_digest(service,'items','edit',[1],{'amount':1}))==64

def test_bulk_selection_changes(service):
    assert m.bulk_selection_changes([1,2],[2,3])['added']==(3,)

def test_bulk_selection_budget(service):
    with pytest.raises(ValueError):m.bulk_selection_budget([1,2],1)

def test_bulk_confirmed_execute(service):
    with pytest.raises(ValueError):m.bulk_confirmed_execute(service,1,'items','edit',[1],{'amount':1},expected='bad')

def test_bulk_plan_report(service):
    assert m.bulk_plan_report(service,'items','edit',[1],{'amount':1})['count']==1

def test_bulk_require_completed(service):
    with pytest.raises(RuntimeError):m.bulk_require_completed({'completed':1},[1,2])
