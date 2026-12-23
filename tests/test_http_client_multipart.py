import pytest
import httpx
from email.parser import BytesParser
from email.policy import default

from pyweb.http_client import ServiceHttp
from pyweb.http_client_multipart import FormField, FileField, encode_multipart


def parse(body):
    return BytesParser(policy=default).parsebytes(
        b"Content-Type: " + body.content_type.encode() + b"\r\n\r\n" + body.content
    )


def test_unicode_text():
    body = encode_multipart([FormField("name", "کابل")])
    assert list(parse(body).iter_parts())[0].get_content() == "کابل"


def test_binary_attachment():
    body = encode_multipart([FileField("file", "data.bin", b"\x00\xff")])
    part = list(parse(body).iter_parts())[0]
    assert part.get_filename() == "data.bin"
    assert part.get_payload(decode=True) == b"\x00\xff"


def test_repeated_fields_and_order():
    body = encode_multipart([FormField("tags[]", "one"), FormField("tags[]", "two")])
    parts = list(parse(body).iter_parts())
    assert [p.get_param("name", header="content-disposition") for p in parts] == ["tags[]"]*2
    assert [p.get_content() for p in parts] == ["one", "two"]


@pytest.mark.parametrize("part", [
    FormField("x\r\nInjected", "a"), FileField("file", "../x.txt", b"x"),
    FileField("file", "x.txt", b"x", "text/plain\r\nX: bad"),
])
def test_reject_header_injection(part):
    with pytest.raises(ValueError):
        encode_multipart([part])


def test_file_budget():
    with pytest.raises(ValueError, match="File budget"):
        encode_multipart([FileField("file", "x.bin", b"abc")], max_file_bytes=2)


def test_field_budget_counts_utf8():
    with pytest.raises(ValueError, match="Field budget"):
        encode_multipart([FormField("name", "é")], max_field_bytes=1)


def test_part_count_bounded():
    with pytest.raises(ValueError, match="Part budget"):
        encode_multipart((FormField("a", "b") for _ in range(3)), max_parts=2)


def test_exact_wire_budget():
    parts = [FormField("name", "value")]
    size = len(encode_multipart(parts).content)
    assert len(encode_multipart(parts, max_bytes=size).content) == size
    with pytest.raises(ValueError, match="wire budget"):
        encode_multipart(parts, max_bytes=size-1)


def test_request_integration_no_redirect_or_retry():
    seen = []
    def handle(request):
        seen.append(request)
        assert request.url.host == "example.test"
        assert request.url.params["id"] == "1"
        assert request.headers["authorization"] == "Bearer token"
        assert int(request.headers["content-length"]) == len(request.content)
        assert request.headers["content-type"].startswith("multipart/form-data; boundary=")
        return httpx.Response(503)
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        service = ServiceHttp("https://example.test", client=client).with_token("token").retry(3)
        assert service.post_multipart("/upload", [FormField("a", "b")], params={"id": 1}).status_code == 503
    assert len(seen) == 1


def test_invalid_path_and_budget_never_send():
    def handle(request):
        pytest.fail("Invalid request was sent")
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        service = ServiceHttp("https://example.test", client=client)
        with pytest.raises(ValueError):
            service.post_multipart("//evil.test", [FormField("a", "b")])
        with pytest.raises(ValueError):
            service.post_multipart("/upload", [FormField("a", "b")], max_bytes=1)


def test_put_patch_and_fluent_header_isolation():
    seen = []
    def handle(request):
        seen.append((request.method, request.headers["content-type"]))
        return httpx.Response(200)
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        service = ServiceHttp("https://example.test", client=client).as_json()
        service.put_multipart("/upload", [FormField("a", "b")])
        service.patch_multipart("/upload", [FormField("a", "b")])
        service.post_json("/upload", {"a": "b"})
    assert [m for m, _ in seen] == ["PUT", "PATCH", "POST"]
    assert all(v.startswith("multipart/form-data;") for _, v in seen[:2])
    assert seen[2][1] == "application/json"
