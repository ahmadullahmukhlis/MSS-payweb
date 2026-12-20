import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/container/src"))
    return importlib.import_module("mss_pyweb_container")
def test_empty(pkg):assert pkg.binding_contract(pkg.Container(),{})["ready"]
def test_missing(pkg):assert pkg.binding_contract(pkg.Container(),{"db":"singleton"})["missing"]==["db"]
def test_instance(pkg):
    c=pkg.Container();c.instance("db",object());assert pkg.binding_contract(c,{"db":"instance"})["ready"]
def test_singleton(pkg):
    c=pkg.Container();c.singleton("db",lambda _:object());assert pkg.binding_contract(c,{"db":"singleton"})["ready"]
def test_scoped(pkg):
    c=pkg.Container();c.scoped("db",lambda _:object());assert pkg.binding_contract(c,{"db":"scoped"})["ready"]
def test_transient(pkg):
    c=pkg.Container();c.bind("db",lambda _:object());assert pkg.binding_contract(c,{"db":"transient"})["ready"]
def test_mismatch(pkg):
    c=pkg.Container();c.bind("db",lambda _:object())
    assert pkg.binding_contract(c,{"db":"singleton"})["mismatches"]==[{"key":"db","expected":"singleton","actual":"transient"}]
def test_no_resolve(pkg):
    c=pkg.Container();calls=[];c.singleton("db",lambda _:calls.append(1))
    pkg.binding_contract(c,{"db":"singleton"});assert not calls
def test_invalid(pkg):
    with pytest.raises(ValueError):pkg.binding_contract(pkg.Container(),{"db":"unknown"})
def test_type(pkg):
    with pytest.raises(TypeError):pkg.binding_contract(None,{})
