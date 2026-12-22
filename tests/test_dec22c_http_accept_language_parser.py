import pytest
from pyweb.http_accept_language_parser import *
C=language_catalog_contract({"en":{"x":"Hi"},"ps":{"x":"سلام"}},"en")
def test_contract():assert C["default"]=="en"
def test_missing():assert language_catalog_missing(C,"ps")==()
def test_require():assert language_catalog_require(C)==C
def test_select():assert language_catalog_select("ps",C)=="ps"
def test_translate():assert language_catalog_translate("ps",C,"x")["text"]=="سلام"
def test_response():assert language_catalog_response("ps",C,"x").headers["content-language"]=="ps"
def test_coverage():assert language_catalog_coverage(C)["en"]["total"]==1
def test_changes():assert language_catalog_changes(C,C)["changed"]==()
def test_dependency():assert callable(language_catalog_dependency(C))
def test_router():assert len(language_catalog_router(C).routes)==1
