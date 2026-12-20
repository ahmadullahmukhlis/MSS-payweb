import pytest
from pyweb import inertia_ssr as m
from markupsafe import Markup
def page():return {"component":"Home","props":{"message":"hello"},"url":"/home","version":"1","clearHistory":False,"encryptHistory":False}
def renderer(p):return Markup("<main>ok</main>")

def test_validate_limits():
    with pytest.raises(ValueError):m.validate_limits(True,100)

def test_encode_page():
    assert b'"component":"Home"' in m.encode_page(page())

def test_validate_markup():
    with pytest.raises(ValueError):m.validate_markup("<main>unsafe</main>")

def test_render_checked():
    assert m.render_checked(renderer,page())==Markup("<main>ok</main>")

def test_BoundedRenderer():
    with pytest.raises(ValueError):m.BoundedRenderer(renderer,max_output_bytes=1)(page())

def test_render_report():
    assert m.render_report(renderer,page())["output_bytes"]==len("<main>ok</main>")

def test_prepare_pages():
    with pytest.raises(ValueError):m.prepare_pages([page()],max_total=1)

def test_render_suite():
    assert m.render_suite(renderer,[page()])[0]["ready"]

def test_suite_summary():
    assert not m.suite_summary([])["ready"]

def test_require_render_suite():
    assert m.require_render_suite(renderer,[page()])["ready"]
