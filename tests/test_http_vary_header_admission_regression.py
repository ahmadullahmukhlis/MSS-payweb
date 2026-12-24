import pytest
from starlette.responses import Response

from pyweb.http_response_vary_policy import (
    merge_vary, parse_vary, remove_vary, set_vary, validate_field,
    vary, vary_fields, vary_inventory,
)


def test_extension_header_field_tokens():
    response = Response()
    vary(response, "X*Name", "X!Other")
    assert vary_fields(response) == ("x*name", "x!other")


def test_duplicate_lines_are_canonicalized_without_losing_other_headers():
    response = Response(headers={"Set-Cookie": "a=1", "Vary": "Accept"})
    response.headers.append("Vary", "ACCEPT, Cookie")
    vary(response, "Accept-Language")
    assert response.headers.getlist("vary") == ["Accept, Cookie, Accept-Language"]
    assert response.headers.getlist("set-cookie") == ["a=1"]


def test_wildcard_never_masks_malformed_fields():
    response = Response(headers={"Vary": "*, bad field"})
    with pytest.raises(ValueError):
        vary(response, "Accept")
    assert response.headers["Vary"] == "*, bad field"


def test_wildcard_dominates_valid_fields():
    response = Response(headers={"Vary": "Accept, *"})
    merge_vary(response, "Cookie")
    assert response.headers["Vary"] == "*"
    remove_vary(response, "Accept")
    assert response.headers["Vary"] == "*"


def test_empty_list_elements_are_ignored():
    assert parse_vary(", Accept,, Cookie, ") == ("accept", "cookie")


@pytest.mark.parametrize("raw", ["Accept\\r\\n", "Accept, \\x00", "Accept, \\u00a0Cookie"])
def test_non_ows_control_and_unicode_are_rejected(raw):
    with pytest.raises(ValueError):
        parse_vary(raw)


def test_field_count_is_bounded_before_deduplication():
    with pytest.raises(ValueError, match="Too many"):
        parse_vary(",".join(["Accept"] * 129))


def test_line_count_is_bounded_even_for_empty_lines():
    with pytest.raises(ValueError):
        vary_inventory(iter([""] * 129))


def test_set_and_merge_reject_embedded_list():
    response = Response(headers={"Vary": "Accept"})
    for operation in (set_vary, merge_vary):
        with pytest.raises(ValueError):
            operation(response, "Cookie, Origin")
        assert response.headers["Vary"] == "Accept"


def test_field_length_is_bounded():
    with pytest.raises(ValueError):
        validate_field("a" * 129)


def test_merge_size_failure_is_atomic():
    response = Response(headers={"Vary": "Accept"})
    with pytest.raises(ValueError):
        merge_vary(response, *["x" + str(i).zfill(3) + "a" * 120 for i in range(70)])
    assert response.headers["Vary"] == "Accept"
