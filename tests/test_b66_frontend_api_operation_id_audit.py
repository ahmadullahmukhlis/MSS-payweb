
import pytest
from types import SimpleNamespace
from pyweb.frontend_api_operation_id_audit import audit_operation_ids,require_unique_operations
def app(paths): return SimpleNamespace(openapi=lambda:{"paths":paths})
@pytest.mark.parametrize("identity", [" ","x\n","x"*257,123,None])
def test_invalid_id(identity):
    with pytest.raises(ValueError): audit_operation_ids(app({"/a":{"get":{"operationId":identity}}}))
def test_invalid_paths():
    with pytest.raises(ValueError): audit_operation_ids(app([]))
def test_invalid_operation():
    with pytest.raises(ValueError): audit_operation_ids(app({"/a":{"get":[]}}))
def test_ignore_path_metadata():
    assert audit_operation_ids(app({"/a":{"parameters":[],"get":{"operationId":"x"}}}),maximum=1)=={}
def test_budget():
    with pytest.raises(ValueError): require_unique_operations(app({"/a":{"get":{"operationId":"x"},"post":{"operationId":"y"}}}),maximum=1)
def test_boolean_budget():
    with pytest.raises(ValueError): audit_operation_ids(app({}),maximum=True)
