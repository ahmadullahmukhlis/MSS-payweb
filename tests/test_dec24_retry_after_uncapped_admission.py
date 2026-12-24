from datetime import datetime,timedelta,timezone
import pytest
import httpx
from pyweb.http_retry_after import (
    retry_after,retry_fits_budget,retry_after_plan,retry_after_remaining_budget,
    retry_budget_policy,retry_budget_admit,retry_budget_response,retry_after_header,
)
NOW=datetime(2026,1,1,tzinfo=timezone.utc)

@pytest.mark.parametrize("value",["120",retry_after_header(NOW+timedelta(seconds=120))])
def test_server_delay_is_not_truncated_for_admission(value):
    assert retry_after(value,now=NOW,maximum=60)==60
    assert not retry_fits_budget(value,1000,now=NOW,maximum=60)
    assert retry_after_remaining_budget(value,1000,now=NOW,maximum=60) is None
    assert retry_after_plan(value,now=NOW,deadline=NOW+timedelta(seconds=1000),maximum=60)=={
        "retry_at":NOW+timedelta(seconds=120),"admitted":False}
    assert retry_budget_admit(value,[],retry_budget_policy(),now=NOW) is None

def test_budget_exact_boundary():
    assert retry_fits_budget("60",60,now=NOW,maximum=60)
    assert retry_after_remaining_budget("60",60,now=NOW,maximum=60)==0
    assert retry_budget_admit("60",[30],retry_budget_policy(total_seconds=90),now=NOW)==60

def test_response_does_not_retry_early():
    response=httpx.Response(503,headers={"Retry-After":"120"})
    assert retry_budget_response(response,"GET",[],retry_budget_policy(),now=NOW) is None

def test_duplicate_header_rejected():
    response=httpx.Response(503,headers=[("Retry-After","1"),("Retry-After","2")])
    with pytest.raises(ValueError):
        retry_budget_response(response,"GET",[],retry_budget_policy(),now=NOW)

def test_unrepresentable_date_rejected_without_overflow():
    assert retry_after_plan("9"*100,now=NOW,deadline=NOW,maximum=60)=={"retry_at":None,"admitted":False}

@pytest.mark.parametrize("value",["10\r\n","\x0010","\u00a010"])
def test_invalid_header_whitespace(value):
    with pytest.raises(ValueError):
        retry_after(value)
