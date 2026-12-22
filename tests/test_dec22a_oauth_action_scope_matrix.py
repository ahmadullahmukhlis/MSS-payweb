import pytest
from types import SimpleNamespace
from pyweb.oauth_action_scope_matrix import *
def make():
    rules={"read":("r",),"write":("w",)}
    return SimpleNamespace(rules=rules,permits=lambda a,g:set(rules[a])<=set(g))
def test_names():assert action_names(make())==("read","write")
def test_required():assert action_required_scopes(make(),"read")==("r",)
def test_document():assert action_matrix_document(make())["write"]==("w",)
def test_permitted():assert action_permitted_names(make(),["r"])==("read",)
def test_selection():
    with pytest.raises(ValueError):action_selection(make(),["read","read"])
def test_all():
    with pytest.raises(PermissionError):action_require_all(make(),["read","write"],["r"])
def test_union():assert action_required_union(make(),["read","write"])==("r","w")
def test_changes():assert action_matrix_changes(make(),make())["changed"]==()
def test_execute():
    called=[]
    with pytest.raises(PermissionError):action_execute_all(make(),["read","write"],["r"],called.append)
    assert called==[]
def test_report():assert action_authorization_report(make(),["r"])["write"]["permitted"] is False
