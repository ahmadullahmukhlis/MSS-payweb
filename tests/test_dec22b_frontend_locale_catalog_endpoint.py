import pytest
from pyweb.frontend_locale_catalog_endpoint import *
C={"en":{"hi":"Hi {name}","bye":"Bye"},"fr":{"hi":"Salut {name}"}}
def test_fields():assert translation_fields("Hi {name}")==("name",)
def test_inventory():assert catalog_placeholder_inventory(C["en"])["bye"]==()
def test_changes():assert "hi" in catalog_placeholder_changes(C["en"],{"hi":"Hi {other}"})
def test_report():assert catalog_placeholder_report(C,"en")["fr"]=={}
def test_parity():assert not require_placeholder_parity(C,"en")["fr"]
def test_render():assert render_translation(C["en"],"hi",{"name":"Ada"})=="Hi Ada"
def test_translate():assert translate_locale(C,"fr","bye",{},default="en")=="Bye"
def test_fallback():assert catalog_fallback_keys(C,"fr",default="en")==("bye",)
def test_coverage():assert catalog_coverage_report(C,"en")["fr"]["translated"]==1
def test_gate():
    with pytest.raises(ValueError):catalog_translation_gate(C,"en")
