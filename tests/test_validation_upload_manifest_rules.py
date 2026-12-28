import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_upload_manifest_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_total_bytes():
    check(rules.total_bytes(3), [{"path":"a","size":3}], [{"path":"a","size":2},{"path":"b","size":2}])


def test_suffix_limit():
    check(rules.suffix_limit({"txt": 2}), [{"path":"a.txt","size":1}], [{"path":"a.jpg","size":1}])


def test_portable_names():
    check(rules.portable_names(), [{"path":"a","size":1},{"path":"b","size":1}], [{"path":"a","size":1},{"path":"A","size":2}])


def test_folder_budget():
    check(rules.folder_budget(3), [{"path":"a/x","size":2},{"path":"b/x","size":2}], [{"path":"a/x","size":2},{"path":"a/y","size":2}])


def test_file_directory_conflicts():
    check(rules.file_directory_conflicts(), [{"path":"a/x","size":1},{"path":"a/y","size":1}], [{"path":"a","size":1},{"path":"a/x","size":1}])
