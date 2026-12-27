import pytest
from fastapi import HTTPException
from pyweb.validation import Validator


def test_field_message():
    v = Validator({"name":"required"})
    assert v.with_messages({("name","Field is required."):"Enter name"}).errors_for({}) == {"name":["Enter name"]}
    assert v.errors_for({}) == {"name":["Field is required."]}


def test_wildcard_and_specific_precedence():
    v = Validator({"a":"required","b":"required"}).with_messages({
        ("*","Field is required."):"Missing :attribute",
        ("a","Field is required."):"Specific",
    })
    assert v.errors_for({}) == {"a":["Specific"],"b":["Missing b"]}


def test_attribute_labels():
    v = Validator({"name":"required"}).with_messages({
        ("*","Field is required."):"Missing :attribute",
    }).with_attributes({"name":"Full name"})
    assert v.first_error({}) == "Missing Full name"


def test_payload_message():
    v = Validator({}).with_messages({("_payload","Must be an object."):"Invalid payload"})
    assert v.errors_for([]) == {"_payload":["Invalid payload"]}


def test_http_and_invalid_configuration():
    v = Validator({"name":"required"}).with_messages({("name","Field is required."):"Enter name"})
    with pytest.raises(HTTPException) as error:
        v.validate_http({})
    assert error.value.detail["errors"] == {"name":["Enter name"]}
    with pytest.raises(ValueError):
        v.with_attributes({"unknown":"Name"})
