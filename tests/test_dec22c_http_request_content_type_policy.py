import pytest
from pyweb.http_request_content_type_policy import *
C=media_contract(["application/json"],{"charset":{"required":False,"validator":media_charset_validator(["utf-8"])}})
def test_schema():assert media_parameter_schema(C["rules"])==C["rules"]
def test_validate():
    with pytest.raises(ValueError):media_parameter_validate({"charset":"latin1"},C["rules"])
def test_contract():assert C["types"]==("application/json",)
def test_value():assert media_contract_validate("application/json; charset=UTF-8",C)[0]=="application/json"
def test_dep():assert callable(media_contract_dependency(C))
def test_charset():assert media_charset_validator(["utf-8"])("UTF-8")
def test_enum():assert not media_parameter_enum(["a"])("b")
def test_registry():assert media_contract_registry({"json":C})["json"]==C
def test_named():assert callable(media_named_dependency({"json":C},"json"))
def test_report():assert not media_contract_report("text/plain",C)["accepted"]
