import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_json_discriminator_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_tagged_body():
    check(rules.tagged_body("kind", {"x": ["id"]}), "{\"kind\":\"x\",\"id\":1}", "{\"kind\":\"x\",\"name\":1}")


def test_version_window():
    check(rules.version_window(1, 3), "{\"version\":2,\"data\":{}}", "{\"version\":0,\"data\":{}}")


def test_exclusive_body():
    check(rules.exclusive_body(["data", "error"]), "{\"error\":{}}", "{\"data\":{},\"error\":{}}")


def test_metadata_namespace():
    check(rules.metadata_namespace("x-"), "{\"meta\":{\"x-id\":1}}", "{\"meta\":{\"id\":1}}")


def test_batch_identity():
    check(rules.batch_identity("id"), "{\"data\":[{\"id\":\"a\"}]}", "{\"data\":[{\"id\":\"a\"},{\"id\":\"a\"}]}")
