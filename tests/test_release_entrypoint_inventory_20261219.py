import pytest
from pyweb import release_console_entrypoint_contract as m
from types import SimpleNamespace
def lookup(name):
    return SimpleNamespace(entry_points=[SimpleNamespace(group="console_scripts",name="payweb",value="pyweb.cli:main"),SimpleNamespace(group="other",name="ignore",value="x:y")])

def test_entrypoint_inventory():
    assert m.entrypoint_inventory("demo",lookup=lookup)=={"payweb":"pyweb.cli:main"}

def test_validate_expected():
    with pytest.raises(ValueError):m.validate_expected({"x":"bad"})

def test_entrypoint_names():
    assert m.entrypoint_names("demo",lookup=lookup)==("payweb",)

def test_entrypoint_target():
    assert m.entrypoint_target("demo","payweb",lookup=lookup)=="pyweb.cli:main"

def test_entrypoint_diff():
    assert m.entrypoint_diff({"a":"x:y"},{"a":"x:z"})["changed"]==("a",)

def test_missing_entrypoints():
    assert m.missing_entrypoints("demo",{"other":"x:y"},lookup=lookup)==("other",)

def test_entrypoint_report():
    assert m.entrypoint_report("demo",{"payweb":"pyweb.cli:main"},lookup=lookup)["changed"]==()

def test_require_exact_entrypoints():
    with pytest.raises(ValueError):m.require_exact_entrypoints("demo",{},lookup=lookup)

def test_entrypoint_digest():
    assert len(m.entrypoint_digest("demo",lookup=lookup))==64

def test_require_entrypoint_digest():
    with pytest.raises(ValueError):m.require_entrypoint_digest("demo","bad",lookup=lookup)
