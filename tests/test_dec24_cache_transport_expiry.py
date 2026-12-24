from datetime import datetime, timedelta, timezone

import httpx
import pytest
from starlette.responses import Response

from pyweb.http_cache_age import (
    transport_age_from_response, transport_cache_apply, transport_cache_decision,
    transport_freshness_lifetime,
)

DATE = "Thu, 24 Dec 2026 00:00:00 GMT"
EXPIRES = "Thu, 24 Dec 2026 00:01:00 GMT"
NOW = datetime(2026, 12, 24, tzinfo=timezone.utc)


@pytest.mark.parametrize("factory", [lambda headers: httpx.Response(200, headers=headers),
                                    lambda headers: Response(headers=headers)])
def test_expires_and_age_integration(factory):
    response = factory({"Date": DATE, "Expires": EXPIRES, "Age": "2"})
    metadata = transport_age_from_response(response, request_time=NOW, response_time=NOW)
    assert transport_freshness_lifetime(response) == 60
    assert transport_cache_decision(response, metadata, NOW)["state"] == "fresh"
    transport_cache_apply(response, metadata, NOW + timedelta(seconds=3))
    assert response.headers["Age"] == "5"


@pytest.mark.parametrize("value", ["0", "invalid", DATE, "Wed, 23 Dec 2026 00:00:00 GMT"])
def test_invalid_or_expired_metadata_is_not_fresh(value):
    assert transport_freshness_lifetime(httpx.Response(200, headers={"Date": DATE, "Expires": value})) == 0


def test_duplicate_expires_is_not_fresh():
    response = httpx.Response(200, headers=[("Date", DATE), ("Expires", EXPIRES), ("Expires", EXPIRES)])
    assert transport_freshness_lifetime(response) == 0


def test_directive_precedence():
    response = httpx.Response(200, headers={"Date": DATE, "Expires": EXPIRES,
                                           "Cache-Control": "max-age=10, s-maxage=20"})
    assert transport_freshness_lifetime(response) == 10
    assert transport_freshness_lifetime(response, shared=True) == 20


def test_explicit_zero_overrides_expires():
    response = httpx.Response(200, headers={"Date": DATE, "Expires": EXPIRES, "Cache-Control": "max-age=0"})
    assert transport_freshness_lifetime(response) == 0


@pytest.mark.parametrize("shared", [True, False])
def test_wildcard_is_not_reusable(shared):
    response = httpx.Response(200, headers={"Date": DATE, "Expires": EXPIRES, "Vary": "*"})
    metadata = transport_age_from_response(response, request_time=NOW, response_time=NOW)
    assert transport_cache_decision(response, metadata, NOW, shared=shared)["state"] == "forbidden"


def test_duplicate_age_rejected_on_httpx():
    response = httpx.Response(200, headers=[("Date", DATE), ("Age", "1"), ("Age", "2")])
    with pytest.raises(ValueError):
        transport_age_from_response(response, request_time=NOW, response_time=NOW)
