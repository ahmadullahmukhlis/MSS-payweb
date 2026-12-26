import pytest
from pyweb.notification_payload_budget import notification_typed_contract,notification_typed_validate

def test_typed_defaults_and_nulls():
    contract=notification_typed_contract({"required":["id"],"optional":["active","name"]},{"id":int,"active":bool,"name":str},defaults={"active":True},nullable=["name"])
    assert notification_typed_validate({"id":1,"name":None},contract)=={"id":1,"active":True,"name":None}
    with pytest.raises(ValueError):notification_typed_validate({"id":True},contract)
    with pytest.raises(ValueError):notification_typed_validate({"id":1,"active":None},contract)
    with pytest.raises(ValueError):notification_typed_validate({"active":False},contract)
    with pytest.raises(ValueError):notification_typed_validate({"id":1,"extra":2},contract)
    with pytest.raises(ValueError):notification_typed_validate({"id":1},contract,maximum=8)

def test_bad_default():
    with pytest.raises(ValueError):
        notification_typed_contract({"optional":["id"]},{"id":int},defaults={"id":False})
