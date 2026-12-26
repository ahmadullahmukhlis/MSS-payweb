import pytest
from pyweb.config_versioned_aliases import ConfigAliases
def a(): return ConfigAliases({"old":"new","legacy":"new"})
def test_canonical(): assert a().canonical("old")=="new"
def test_alias(): assert a().is_alias("old")
def test_for(): assert a().aliases_for("new")==("old","legacy")
def test_inventory(): assert a().inventory()=={"old":"new","legacy":"new"}
def test_normalize():
    assert a().normalize({"old":1})=={"new":1}
    with pytest.raises(ValueError): a().normalize({"old":1,"new":1})
def test_used(): assert a().used_aliases({"old":1})==("old",)
def test_missing(): assert a().missing({},["old","new"])==("new",)
def test_require(): assert a().require({"old":1},["new"])=={"new":1}
def test_defaults(): assert a().with_defaults({"old":2},{"new":1})=={"new":2}
def test_report(): assert a().report({"old":"secret"})=={"keys":("new",),"aliases":("old",)}
