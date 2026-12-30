import pytest
from pyweb.validation import Validator,ValidationError


def test_nested_envelope_errors_support_wildcard_messages():
    validator=Validator({"name":"required|string"}).with_messages({
        ("*","Field is required."):"Missing :attribute.",
        ("*","Must be array."):"Expected list for :attribute.",
        ("*","Array exceeds limit."):"Too many :attribute.",
    })
    cases=[
        (lambda:validator.validate_at({},"user"),{"user":["Missing user."]}),
        (lambda:validator.validate_array_at({},"users"),{"users":["Missing users."]}),
        (lambda:validator.validate_array_at({"users":{}},"users"),{"users":["Expected list for users."]}),
        (lambda:validator.validate_array_at({"users":[{},{}]},"users",maximum=1),{"users":["Too many users."]}),
    ]
    for call,expected in cases:
        with pytest.raises(ValidationError) as exc:call()
        assert exc.value.errors==expected
    with pytest.raises(ValidationError) as exc:
        validator.validate_array_at({"users":[{}]},"users")
    assert exc.value.errors=={"users.0.name":["Missing name."]}
