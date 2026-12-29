import pytest
from pyweb.nested_validation import Each, Field, NestedValidator, Object
from pyweb.validation import ValidationError


def test_distinct_scalar_values():
    validator=NestedValidator(Object({"codes":Each(Field("string"),distinct=True)}))
    assert validator.validate({"codes":["A","B"]})=={"codes":["A","B"]}
    assert validator.errors_for({"codes":["A","B","A"]})=={
        "codes.0":["Field must be distinct."],"codes.2":["Field must be distinct."]}


def test_distinct_object_keys_with_localized_errors():
    validator=NestedValidator(Object({"items":Each(Object({"sku":Field("string"),
        "qty":Field("integer")}),distinct_by="sku",ignore_case=True)}),
        messages={"items.*.sku":"Choose a unique SKU."})
    data={"items":[{"sku":"ABC","qty":1},{"sku":"abc","qty":2}]}
    assert validator.errors_for(data)=={"items.0.sku":["Choose a unique SKU."],
        "items.1.sku":["Choose a unique SKU."]}
    assert validator.describe_path("items")["distinct_by"]=="sku"


def test_distinct_is_strict_by_type_and_skips_null():
    validator=NestedValidator(Object({"values":Each(Field([],nullable=True),distinct=True)}))
    assert validator.validate({"values":[1,True,1.0,"1",None,None]})=={
        "values":[1,True,1.0,"1",None,None]}


def test_distinct_optional_record_fields_and_projection():
    validator=NestedValidator(Object({"items":Each(Object({"id":Field("integer",
        required=False)},reject_unknown=False),distinct_by="id")}))
    assert validator.validate({"items":[{},{"id":2,"admin":True},{}]})=={
        "items":[{},{"id":2},{}]}


def test_distinct_nested_arrays_use_independent_scopes():
    validator=NestedValidator(Object({"groups":Each(Object({"codes":Each(
        Field("string"),distinct=True)}))}))
    assert validator.passes({"groups":[{"codes":["X"]},{"codes":["X"]}]})
    assert validator.errors_for({"groups":[{"codes":["X","X"]},{"codes":["X"]}]})=={
        "groups.0.codes.0":["Field must be distinct."],
        "groups.0.codes.1":["Field must be distinct."]}


def test_distinct_invalid_values_and_configuration():
    validator=NestedValidator(Object({"values":Each(Field([]),distinct=True)}))
    assert validator.errors_for({"values":[["x"]]})=={
        "values.0":["Expected a scalar distinct value."]}
    for node in (Each(Field("string"),ignore_case=True),
                 Each(Object({"id":Field("integer")}),distinct=True),
                 Each(Object({"id":Field("integer")}),distinct_by="missing"),
                 Each(Field("integer"),distinct=1)):
        with pytest.raises(ValueError):NestedValidator(Object({"values":node}))


def test_distinct_error_budget():
    validator=NestedValidator(Object({"values":Each(Field("integer"),distinct=True)}),
                              max_errors=1)
    with pytest.raises(ValidationError) as exc:
        validator.validate({"values":[1,1,1]})
    assert len(exc.value.errors)==1
