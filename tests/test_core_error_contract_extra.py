import httpx
import pytest
from pyweb.http_api_error_contract_test import *
def response():return httpx.Response(422,json={"errors":{"name":["required"]}})
def test_required():assert assert_error_required_keys(response(),["errors"],status=422)
def test_exact():
    with pytest.raises(AssertionError):assert_error_exact_keys(response(),[],status=422)
def test_count():assert assert_error_message_count(response(),"name",1)
def test_duplicates():assert assert_error_no_duplicate_messages(response())
def test_range():assert assert_error_status_range(response())
