import json,pytest
from pyweb.cli_test_summary import *
S={"unit":["tests/unit"],"api":["tests/api"]}
def run(code=0):return named_suite_run(S,runner=lambda _:code,clock=lambda:0)
def test_plan():assert named_suite_plan(S)["unit"]==("tests/unit",)
def test_select():assert tuple(named_suite_selection(S,["api"]))==("api",)
def test_commands():assert named_suite_commands(S)["unit"][-1]=="tests/unit"
def test_run():assert named_suite_run(S,runner=lambda _:1,clock=lambda:0,fail_fast=True)["skipped"]==("api",)
def test_failures():assert named_suite_failures(run(1))==("unit","api")
def test_retry():assert named_suite_retry(S,run(1),runner=lambda _:0,clock=lambda:0)["success"]
def test_require():
    with pytest.raises(RuntimeError):named_suite_require(run(1),["unit"])
def test_durations():assert named_suite_durations(run())=={"unit":0,"api":0}
def test_compare():assert set(named_suite_compare(run(),run(1))["regressed"])=={"unit","api"}
def test_json():assert json.loads(named_suite_json(run()))["reports"]["unit"]["success"]
