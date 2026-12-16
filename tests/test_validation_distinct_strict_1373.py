from pyweb.validation import Validator

def test_distinct_strict_distinguishes_scalar_types():
    validator=Validator({"items":"distinct_strict"})
    assert validator.passes({"items":[True,1,1.0,"1"]})
    assert validator.fails({"items":[1,1]})
    assert validator.fails({"items":[{"a":1},{"a":1}]})
    assert validator.fails({"items":"abc"})
