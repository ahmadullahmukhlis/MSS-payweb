import pytest
from pyweb.notification_template_context_contract import *
F={"name":ContextField()}
R={"hello":F}
def test_contract():
    with pytest.raises(ValueError):context_contract({"bad":1})
def test_registry():assert context_registry(R)==R
def test_validate():
    with pytest.raises(ValueError):context_validate({"name":1},F)
def test_defaults():assert context_defaults(F,{},{"name":"a"})=={"name":"a"}
def test_named(monkeypatch):
    import pyweb.notification_template_context_contract as m
    monkeypatch.setattr(m,"render_checked",lambda c,n,l,v,f,**kw:v["name"])
    assert context_render_named(None,R,"hello","en",{"name":"a"})=="a"
def test_batch(monkeypatch):
    import pyweb.notification_template_context_contract as m
    monkeypatch.setattr(m,"render_checked",lambda c,n,l,v,f,**kw:v["name"])
    with pytest.raises(ValueError):context_render_batch(None,R,[{"name":"hello","locale":"en","context":{"name":"ab"}}],max_bytes=1)
def test_authorized():
    with pytest.raises(PermissionError):context_authorized_render(None,R,"hello","en",{},actor=None,authorize=lambda *_:True)
def test_document():assert context_contract_document(F)["name"]["kind"]=="str"
def test_load():assert context_contract_load(context_contract_document(F))==F
def test_report():assert context_registry_report(R)["hello"]==context_contract_document(F)
