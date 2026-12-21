import pytest
from pyweb import api_error_collection as e
from pyweb.validation import ValidationError
A=e.FieldError("name","invalid","Required")
B=e.FieldError("age","numeric","Number")
def test_from(): assert e.field_error_from_dict({"field":"name","code":"invalid","message":"Required"})==A
def test_inventory():
    assert e.field_error_inventory(e.error_documents([A]))==(A,)
    with pytest.raises(ValueError): e.field_error_inventory(e.error_documents([A,B]),maximum=1)
def test_validation(): assert e.validation_field_errors(ValidationError({"name":["Required"]}))==(A,)
def test_counts(): assert e.error_count_by_code([A,A,B])=={"invalid":1,"numeric":1}
def test_fields(): assert e.error_fields([A,B])==("name","age")
def test_select(): assert e.error_select([A,B],["age"])==(B,)
def test_prefix(): assert e.error_prefix([A],"user")[0].field=="user.name"
def test_bag(): assert e.error_message_bag([A]).get("name")==("Required",)
def test_problem(): assert e.error_problem([A]).status_code==422
def test_merge(): assert e.error_merge([A],[A,B])==(A,B)
