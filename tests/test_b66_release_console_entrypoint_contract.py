
import pytest
from types import SimpleNamespace
from pyweb.release_console_entrypoint_contract import verify_entrypoints
def entry(name="demo",value="demo.cli:app",group="console_scripts"):
    return SimpleNamespace(name=name,value=value,group=group)
def lookup(*entries): return lambda name:SimpleNamespace(entry_points=iter(entries))
def test_exact_match():
    assert verify_entrypoints("demo",{"demo":"demo.cli:app"},lookup=lookup(entry()),exact=True)=={"demo":"demo.cli:app"}
def test_extra_rejected():
    with pytest.raises(ValueError): verify_entrypoints("demo",{},lookup=lookup(entry()),exact=True)
def test_extra_default():
    assert verify_entrypoints("demo",{},lookup=lookup(entry()))=={"demo":"demo.cli:app"}
def test_other_group():
    assert verify_entrypoints("demo",{},lookup=lookup(entry(group="plugins")),exact=True)=={}
def test_inventory_budget():
    with pytest.raises(ValueError): verify_entrypoints("demo",{},lookup=lookup(entry(),entry("other")),maximum=1)
def test_expected_manifest():
    with pytest.raises(ValueError): verify_entrypoints("demo",{"demo":None},lookup=lookup())
def test_invalid_name():
    with pytest.raises(ValueError): verify_entrypoints(" ",{},lookup=lookup())
def test_invalid_value():
    with pytest.raises(ValueError): verify_entrypoints("demo",{},lookup=lookup(entry(value=" ")))
def test_invalid_exact_flag():
    with pytest.raises(ValueError): verify_entrypoints("demo",{},lookup=lookup(),exact=1)
def test_duplicate():
    with pytest.raises(ValueError): verify_entrypoints("demo",{},lookup=lookup(entry(),entry()))
