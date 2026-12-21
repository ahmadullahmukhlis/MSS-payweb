import pytest
from pyweb.config_cache import *
def test_contract():
    with pytest.raises(ValueError):config_contract({"bad..key":str})
def test_validate():assert config_validate(Config({}),{"x":lambda _:True})=={"x":"missing"}
def test_require():
    with pytest.raises(ValueError):config_require_contract(Config({"x":1}),{"x":lambda _:False})
def test_type():assert not config_type_rule(int)(True)
def test_range():assert config_range_rule(1,3)(2)
def test_choice():assert not config_choice_rule([1])(True)
def test_overlay():assert config_validated_overlay(Config({"x":1}),{"x":2},{"x":config_type_rule(int)}).get("x")==2
def test_env():assert config_environment_overlay(Config({}),{"PORT":"3"},{"port":("PORT",int)},{"port":config_range_rule(1,5)}).get("port")==3
def test_report():assert config_contract_report(Config({"x":1}),{"x":config_type_rule(int)})["valid"]
def test_load(tmp_path):
    (tmp_path/"config").mkdir();(tmp_path/"config"/"app.json").write_text('{"port":1}')
    assert config_checked_load(tmp_path,{"app.port":config_type_rule(int)}).get("app.port")==1
