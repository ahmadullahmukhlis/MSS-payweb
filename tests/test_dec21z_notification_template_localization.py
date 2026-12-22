import pytest
from pyweb.notification_template_localization import *
C=LocalizedNotifications({"en":{"hello":"Hi {{ name }}"},"fr":{"hello":"Salut {{ name }}"}})
R={"hello":["name"]}
def test_rules():
    with pytest.raises(ValueError):localized_template_requirements(C,{"missing":[]})
def test_variables():assert localized_template_variables(C,"fr","hello")==("fr",{"name"})
def test_report():assert localized_contract_report(C,R,["fr"])["fr"]["hello"]["missing_fields"]==()
def test_ready():assert not localized_contract_ready(localized_contract_report(C,R,["de"]))
def test_require():
    with pytest.raises(ValueError):localized_require_contract(C,R,["de"])
def test_render():assert localized_render_checked(C,"fr","hello",{"name":"A"},R)=="Salut A"
def test_documents():assert localized_render_documents(C,[{"locale":"fr","name":"hello","values":{"name":"A"}}],R)==("Salut A",)
def test_digest():assert len(localized_catalog_digest(C))==64
def test_changes():assert localized_catalog_changes(C,C)["changed"]==()
def test_release():assert localized_release_gate(C,R,["fr"],localized_catalog_digest(C))["fr"]["hello"]["resolved"]=="fr"
