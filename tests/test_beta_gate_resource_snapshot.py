import pytest
from pyweb.services import Gate


def test_resource_decision_report():
    gate = Gate()
    resources = [1, 2, 3]
    def check(user, resource):
        resources.clear()
        return resource <= user
    gate.define("read", check)
    assert gate.resource_decision_report("read", 2, resources) == {
        "decisions": ((1, True), (2, True), (3, False)), "granted": 2, "denied": 1}
    with pytest.raises(ValueError):
        gate.resource_decision_report("", 2, [])
