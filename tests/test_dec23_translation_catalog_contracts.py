from pyweb.locale_formatting import *

def test_catalog_require():
    assert catalog_require({"en":{"a":"A"}},"ps","a")=="A"

def test_catalog_render():
    assert catalog_render({"en":{"a":"Hi :name"}},"en","a",{"name":"A"})=="Hi A"

def test_catalog_report():
    assert catalog_report({"en":{"a":"A"},"ps":{}},"ps")["missing"]==("a",)

def test_catalog_require_complete():
    assert catalog_require_complete({"en":{"a":"A"},"ps":{"a":"B"}},"ps")["coverage"]==(1,1)

def test_catalog_diff():
    assert catalog_diff({"a":"A"},{"a":"B"})["changed"]==("a",)

def test_catalog_select():
    assert catalog_select({"a":"A","b":"B"},["b"])=={"b":"B"}

def test_catalog_namespace():
    assert catalog_namespace({"app.title":"A","x":"B"},"app")=={"title":"A"}

def test_catalog_flatten():
    assert catalog_flatten({"app":{"title":"A"}})=={"app.title":"A"}

def test_catalog_empty_keys():
    assert catalog_empty_keys({"a":" ","b":"B"})==("a",)

def test_catalog_fill_missing():
    assert catalog_fill_missing({"a":"B"},{"a":"A","b":"C"})=={"a":"B","b":"C"}
