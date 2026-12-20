import pytest
from pyweb import database_foreign_key_action_contract as m
from unittest.mock import patch
def actions():return {("a",):{"ondelete":"CASCADE","onupdate":"NO ACTION"},("b",):{"ondelete":"SET NULL","onupdate":"RESTRICT"}}

def test_normalize_action():
    assert m.normalize_action("cascade")=="CASCADE"

def test_action_inventory():
    with patch.object(m,"verify_actions",return_value=actions()):assert m.action_inventory(None,"t")==actions()

def test_keys_with_action():
    assert m.keys_with_action(actions(),"cascade")==( ("a",),)

def test_delete_cascades():
    assert m.delete_cascades(actions())==( ("a",),)

def test_nullifying_keys():
    assert m.nullifying_keys(actions())==( ("b",),)

def test_action_mismatches():
    assert m.action_mismatches(actions(),{("a",):{"ondelete":"restrict"}})

def test_action_changes():
    assert m.action_changes(actions(),{})[("a",)]["after"] is None

def test_action_summary():
    assert m.action_summary(actions())["ondelete"]["CASCADE"]==1

def test_action_report():
    with patch.object(m,"action_inventory",return_value=actions()):assert m.action_report(None,"t",{})["mismatches"]=={}

def test_require_no_delete_cascades():
    with pytest.raises(ValueError):
        m.require_no_delete_cascades(actions())
