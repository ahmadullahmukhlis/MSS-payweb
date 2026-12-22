import asyncio
import pytest
import httpx
from pyweb import testing_asgi_request_concurrency as m
r=httpx.Response(200,json={'id':1},headers={'x-id':'a'})
s=httpx.Response(201,json={'id':2},headers={'x-id':'b'})

def test_response_header_values():
    assert m.response_header_values([r,s],'x-id')==('a','b')

def test_scenario_assert_header_sequence():
    assert m.scenario_assert_header_sequence([r,s],'x-id',['a','b'])==('a','b')

def test_scenario_assert_body_budget():
    assert m.scenario_assert_body_budget([r],100)==(r,)

def test_scenario_assert_json_fields():
    assert m.scenario_assert_json_fields([r],['id'])==(r,)

def test_scenario_assert_unique_json():
    assert m.scenario_assert_unique_json([r,s],'id')==(1,2)

def test_scenario_assert_no_redirects():
    assert m.scenario_assert_no_redirects([r,s])==(r,s)

def test_scenario_assert_status_budget():
    assert m.scenario_assert_status_budget([r,s])==(r,s)

def test_scenario_response_summary():
    assert m.scenario_response_summary([r,s])['successes']==2

def test_execute_scenario_budgeted():
    assert len(asyncio.run(m.execute_scenario_budgeted(_app(),[{'method':'GET','path':'/','expected':200}],maximum_body_bytes=100)))==1

def test_execute_scenario_json_contract():
    assert len(asyncio.run(m.execute_scenario_json_contract(_app(),[{'method':'GET','path':'/'}],fields=['id'])))==1

def _app():
    from fastapi import FastAPI
    app=FastAPI()
    @app.get('/')
    def route(): return {'id':1}
    return app

def test_duplicate_identity():
    with pytest.raises(AssertionError): m.scenario_assert_unique_json([r,r],'id')
