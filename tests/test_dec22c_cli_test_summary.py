import pytest
from pyweb.cli_test_summary import (named_suite_plan,named_suite_select,named_suite_commands,named_suite_execute,named_suite_pending,named_suite_failed,named_suite_retry_plan,named_suite_budget,named_suite_require_complete,named_suite_summary,test_exit_report as exit_report)
PLAN={"unit":["tests/unit"],"api":["tests/api"]}

def test_plan():
    assert named_suite_plan(PLAN)["unit"]==("tests/unit",)

def test_select():
    assert tuple(named_suite_select(PLAN,["api"]))==("api",)

def test_commands():
    assert named_suite_commands(PLAN)["unit"][1:3]==["-m","pytest"]

def test_execute():
    ticks=iter([0,1])
    result=named_suite_execute(PLAN,runner=lambda argv:1,clock=lambda:next(ticks),fail_fast=True)
    assert tuple(result)==("unit",)

def test_pending():
    assert named_suite_pending(PLAN,{"unit":{}})==("api",)

def test_failed():
    assert named_suite_failed({"unit":exit_report(1,10)})==("unit",)

def test_retry():
    assert named_suite_retry_plan(PLAN,{"unit":exit_report(1,10)})=={"unit":("tests/unit",)}

def test_budget():
    assert not named_suite_budget({"unit":exit_report(0,20)},maximum_ms=10)["within_budget"]

def test_require():
    with pytest.raises(ValueError):
        named_suite_require_complete(PLAN,{})

def test_summary():
    assert named_suite_summary(PLAN,{})["planned"]==2
