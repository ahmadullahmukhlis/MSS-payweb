import pytest,httpx
from fastapi import HTTPException
from pyweb.scout_search_errors import search_result
def test_errors_do_not_expose_provider_details():
    headers={"Cache-Control":"private, no-store"}
    def fail(exc):
        def operation():raise exc
        return operation
    for exc,status in [(PermissionError("secret"),403),(httpx.ReadTimeout("secret"),504),(httpx.ConnectError("secret"),502),(ValueError("secret"),502)]:
        with pytest.raises(HTTPException) as error:search_result(fail(exc),headers=headers)
        assert error.value.status_code==status and "secret" not in error.value.detail
        assert error.value.headers==headers
    assert search_result(lambda:[{"id":1}],headers=headers)==[{"id":1}]
