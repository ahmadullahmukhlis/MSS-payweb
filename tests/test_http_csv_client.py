import httpx
import pytest
from pyweb.http_client import ServiceHttp
from pyweb.http_csv_client import CsvImportPolicy, fetch_csv


def get(raw, policy, *, media="text/csv", status=200, **options):
    def handler(request):
        assert request.headers["accept"] == "text/csv"
        assert request.url.host == "example.test"
        return httpx.Response(status, headers={"Content-Type":media}, stream=httpx.ByteStream(raw))
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        return fetch_csv(ServiceHttp("https://example.test", client=client), "/csv", policy, **options)


def test_typed_csv_unicode_bom_and_multiline():
    raw = 'id;name\r\n1;"کابل\nشهر"\r\n'.encode("utf-8-sig")
    policy = CsvImportPolicy(("id","name"), delimiter=";", unique_keys=("id",))
    assert get(raw, policy, parsers={"id":int},
               validator=lambda row: row["id"] > 0) == ({"id":1,"name":"کابل\nشهر"},)


@pytest.mark.parametrize("raw,policy", [
    (b'other\n1\n', CsvImportPolicy(("id",))),
    (b'id\n1\n2\n', CsvImportPolicy(("id",), max_rows=1)),
    (b'id\nabc\n', CsvImportPolicy(("id",), max_cell_bytes=2)),
    (b'id\n""\n', CsvImportPolicy(("id",), allow_blank=False)),
    (b'id\n1\n1\n', CsvImportPolicy(("id",), unique_keys=("id",))),
    (b'id\n1,2\n', CsvImportPolicy(("id",))),
    (b'id\n\xff\n', CsvImportPolicy(("id",))),
])
def test_invalid_records(raw, policy):
    with pytest.raises(ValueError):
        get(raw, policy)


def test_limits_and_response_admission():
    policy = CsvImportPolicy(("id",), max_bytes=4, max_cell_bytes=4)
    with pytest.raises(ValueError):
        get(b'id\n1\n', policy)
    with pytest.raises(ValueError):
        get(b'id\n', policy, media="text/html")
    with pytest.raises(httpx.HTTPStatusError):
        get(b'id\n', policy, status=302)


def test_parser_and_validator():
    policy = CsvImportPolicy(("id",), unique_keys=("id",))
    with pytest.raises(ValueError, match="Duplicate"):
        get(b'id\n01\n1\n', policy, parsers={"id":int})
    with pytest.raises(ValueError, match="rejected"):
        get(b'id\n1\n', policy, validator=lambda row: False)


def test_invalid_parser_rejected_before_network():
    def handler(request):
        pytest.fail("Invalid configuration made a network request")
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(ValueError):
            fetch_csv(ServiceHttp("https://example.test", client=client), "/csv",
                      CsvImportPolicy(("id",)), parsers={"wrong":str})
