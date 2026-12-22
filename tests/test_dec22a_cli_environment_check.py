import pytest
from pyweb.cli_environment_check import *
def test_names():
    with pytest.raises(ValueError):environment_name_policy(["bad"])
def test_groups():assert environment_group_presence({"A":"x"},{"x":["A","B"]})=={"x":{"A":True,"B":False}}
def test_partial():assert environment_group_issues({"A":"x"},{"x":["A","B"]})==("x",)
def test_forbidden():assert environment_forbidden_presence({"A":"x"},["A"])==("A",)
def test_boolean():assert environment_boolean_status({"A":"false"},["A"])=={"A":True}
def test_report():assert environment_contract_report({},required=["A"])["missing"]==("A",)
def test_ready():assert environment_contract_ready(environment_contract_report({}))
def test_require():
    with pytest.raises(RuntimeError):require_environment_contract({},required=["A"])
def test_changes():assert environment_contract_changes({},{"A":"x"},required=["A"])["missing"]["resolved"]==("A",)
def test_json():assert "private-value" not in environment_contract_json({"A":"private-value"},required=["A"])
