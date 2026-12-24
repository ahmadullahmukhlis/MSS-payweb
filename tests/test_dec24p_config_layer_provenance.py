import pytest
from pyweb.config_layer_provenance import layer_write_authorized,layer_write_resolve,layer_inventory,resolve_strict_sources,provenance_report

def test_policy_mutation_cannot_change_resolved_inventory():
    layer={"safe":1}
    def authorize(actor,name,key):
        layer["unsafe"]=2
        layer["safe"]=99
        return True
    values,sources=layer_write_authorized([("env",layer)],{"env":["safe"]},
        actor="operator",authorize=authorize)
    assert values=={"safe":1}
    assert sources=={"safe":"env"}

def test_inventory_top_level_snapshot():
    layer={"a":1}
    rows=layer_inventory([("base",layer)])
    layer["a"]=2
    assert rows==(("base",{"a":1}),)

def test_strict_source_and_reports():
    rows=[("base",{"a":1}),("env",{"a":2})]
    assert resolve_strict_sources(iter(rows),{"a":["base","env"]})[0]=={"a":2}
    with pytest.raises(ValueError):resolve_strict_sources(rows,{"a":["env"]})
    assert provenance_report(iter(rows))["overridden"]==("a",)
    with pytest.raises(PermissionError):layer_write_resolve(rows,{"base":["a"]})
