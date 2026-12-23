import pytest
from pyweb.notification_template_catalog import NotificationCatalog
@pytest.fixture
def c(): return NotificationCatalog({("welcome","en"):"Hello {{ name }}",("welcome","fr"):"Bonjour {{ name }}",("bye","en"):"Bye"})

def test_count(c):
    assert c.count()==3

def test_select_names(c):
    assert c.select_names(["welcome"]).count()==2

def test_select_locales(c):
    assert c.select_locales(["fr"]).count()==1

def test_exact_source(c):
    assert c.exact_source("bye","en")=="Bye"

def test_syntax_errors(c):
    assert c.with_templates({("bad","en"):"{{"}).syntax_errors()=={("bad","en"):1}

def test_source_manifest(c):
    assert len(c.source_manifest())==3

def test_manifest_diff(c):
    assert c.manifest_diff(c.with_templates({("bye","en"):"Goodbye"}))["changed"]==(("bye","en"),)

def test_fallback_missing(c):
    assert c.fallback_missing()==()

def test_require_valid_sources(c):
    assert c.require_valid_sources() is c

def test_render_context_projection(c):
    assert c.render_context_projection("welcome","fr",{"name":"Ali","secret":123})=={"name":"Ali"}
