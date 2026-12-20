import pytest
from pyweb import database_check_constraint_inventory as m
from unittest.mock import patch
def rows():return [{"name":"ck_positive","expression":"amount > 0"},{"name":None,"expression":"x < 5"}]

def test_named_checks():
    assert m.named_checks(rows())=={"ck_positive":"amount > 0"}

def test_unnamed_checks():
    assert m.unnamed_checks(rows())==("x < 5",)

def test_missing_checks():
    assert m.missing_checks(rows(),["other"])==("other",)

def test_extra_checks():
    assert m.extra_checks(rows(),[])==("ck_positive",)

def test_expression_mismatches():
    assert m.expression_mismatches(rows(),{"ck_positive":"amount >= 0"})["ck_positive"]["actual"]=="amount > 0"

def test_constraint_changes():
    assert m.constraint_changes(rows(),[])["removed"]==("ck_positive",)

def test_check_summary():
    assert m.check_summary(rows())["total"]==2

def test_check_report():
    with patch.object(m,"check_inventory",return_value=rows()):assert m.check_report(None,"t")["summary"]["unnamed"]==1

def test_require_expressions():
    with patch.object(m,"check_inventory",return_value=rows()),pytest.raises(ValueError):m.require_expressions(None,"t",{"ck_positive":"x"})

def test_require_named_checks():
    with patch.object(m,"check_inventory",return_value=rows()),pytest.raises(ValueError):m.require_named_checks(None,"t")
