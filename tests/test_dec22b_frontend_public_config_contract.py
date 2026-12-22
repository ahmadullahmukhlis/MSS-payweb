import pytest
from pyweb.frontend_public_config_contract import *
R={"PUBLIC_ENABLED":{"type":bool,"default":False},"PUBLIC_LIMIT":{"type":int,"check":lambda x:x>0}}
V={"PUBLIC_LIMIT":2,"SECRET":"hidden"}
def test_rules():assert public_config_rules(R)["PUBLIC_LIMIT"]["type"] is int
def test_values():assert public_config_rule_values(V,R)["PUBLIC_ENABLED"] is False
def test_validate():
    with pytest.raises(ValueError):public_config_validate_rules({"PUBLIC_LIMIT":0},R)
def test_report():assert public_config_rule_report(V,R)["defaulted"]==("PUBLIC_ENABLED",)
def test_manifest():assert "SECRET" not in public_config_rule_manifest(V,R)["json"]
def test_response():assert public_config_rule_response(V,R).status_code==200
def test_changes():assert public_config_rule_changes(R,{"PUBLIC_ENABLED":R["PUBLIC_ENABLED"]})["removed"]==("PUBLIC_LIMIT",)
def test_compat():
    with pytest.raises(ValueError):public_config_require_compatible_rules(R,{})
def test_env():assert public_config_environment_values({"PUBLIC_LIMIT":"2","PUBLIC_ENABLED":"true"},R)["PUBLIC_ENABLED"]
def test_router():assert public_config_rule_router(V,R).routes[0].path=="/frontend/config"
