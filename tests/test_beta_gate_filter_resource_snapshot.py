import pytest
from pyweb.services import Gate


def test_filter_authorized_snapshot():
    gate = Gate()
    resources = [1, 2, 3]
    def check(user, resource):
        resources.clear()
        return resource <= user
    gate.define("read", check)
    assert gate.filter_authorized("read", 2, resources) == (1, 2)


def test_decisions_snapshot():
    gate = Gate()
    resources = [1, 2]
    def check(user, resource):
        resources.clear()
        return True
    gate.define("read", check)
    assert gate.decisions_for_resources("read", None, resources) == (True, True)
