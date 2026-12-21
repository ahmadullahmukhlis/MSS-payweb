import pytest
from starlette.responses import Response
from pyweb.security_cookie_policy_contract import CookiePolicy
from pyweb.security_cookie_lifetime_policy import CookieLifetime

@pytest.fixture
def lifetime():
    return CookieLifetime(CookiePolicy(name='session'),maximum_age=100)

from pyweb.security_cookie_lifetime_policy import validate_age, cookie_age_remaining, cookie_expired, cookie_renewal_due, cookie_lifetime_with_maximum, cookie_issue_until, cookie_lifetime_report, issue_cookie_batch, clear_cookie_batch, cookie_rotate

def test_validate_age(lifetime):
    assert validate_age(lifetime,60)==60


def test_cookie_age_remaining(lifetime):
    assert cookie_age_remaining(lifetime,10,20,60)==50


def test_cookie_expired(lifetime):
    assert cookie_expired(lifetime,10,70,60)


def test_cookie_renewal_due(lifetime):
    assert cookie_renewal_due(lifetime,10,65,60,within=5)


def test_cookie_lifetime_with_maximum(lifetime):
    assert cookie_lifetime_with_maximum(lifetime,120).maximum_age==120


def test_cookie_issue_until(lifetime):
    assert cookie_issue_until(lifetime,Response(),'test',now=1,deadline=61).headers.get('set-cookie') is not None


def test_cookie_lifetime_report(lifetime):
    assert cookie_lifetime_report(lifetime)['maximum_age']==100


def test_issue_cookie_batch(lifetime):
    assert len(issue_cookie_batch(Response(),[(lifetime,'test',60)]).headers.getlist('set-cookie'))==1


def test_clear_cookie_batch(lifetime):
    assert 'Max-Age=0' in clear_cookie_batch(Response(),[lifetime]).headers['set-cookie']


def test_cookie_rotate(lifetime):
    assert cookie_rotate(lifetime,Response(),'new',age=60,authorize=lambda:True).headers.get('set-cookie') is not None
