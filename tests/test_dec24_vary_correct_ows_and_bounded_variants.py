import asyncio
import pytest
from starlette.responses import Response
from starlette.datastructures import Headers
from pyweb.http_response_vary_policy import (
    parse_vary,vary_fields,variant_matches,variant_key,vary_dimensions,
    vary_middleware,vary_cache_contract_verify,
)

def test_optional_whitespace_does_not_strip_field_letters():
    assert parse_vary("Accept, Content-Type, test")==("accept","content-type","test")
    assert parse_vary(" \tAccept\t ,\t Origin ")==("accept","origin")
    with pytest.raises(ValueError):parse_vary("Accept\\")
    assert vary_fields(Response(headers={"Vary":"Accept, ACCEPT"}))==("accept",)

def test_missing_and_empty_dimensions_are_distinct():
    response=Response(headers={"Vary":"Accept"})
    missing=Headers()
    empty=Headers({"accept":""})
    assert not variant_matches(response,missing,empty)
    assert variant_key(response,missing)!=variant_key(response,empty)

def test_variant_limits_apply_before_comparison():
    response=Response(headers={"Vary":"Accept"})
    large=Headers({"accept":"a"*16385})
    with pytest.raises(ValueError):variant_matches(response,large,large)
    many=Headers(raw=[(b"accept",b"")]*1001)
    with pytest.raises(ValueError):vary_dimensions(response,many)

def test_coroutine_predicate_rejected():
    async def run():
        async def app(*args):pytest.fail("App should not run")
        async def predicate(scope):return True
        with pytest.raises(TypeError):
            await vary_middleware(app,["Accept"],predicate=predicate)({"type":"http"},None,None)
    asyncio.run(run())

def test_invalid_digest_rejected():
    with pytest.raises(ValueError):vary_cache_contract_verify({"fields":["Accept"]},"é"*64)
