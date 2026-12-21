import asyncio,httpx
from fastapi import FastAPI
def _app():
    app=FastAPI()
    @app.post('/')
    def route(data:dict):return data
    return app

from pyweb.testing_asgi_request_concurrency import scenario_document, scenario_inventory, scenario_expected, scenario_assert, execute_payload_scenarios, execute_payload_checked, execute_payload_waves, scenario_assert_json, execute_payload_report, scenario_assert_distinct_header

def test_scenario_document():
    row={'method':'POST','path':'/','json':{'x':1},'expected':200}
    assert scenario_document({'method':'POST','path':'/','json':{'x':1}})['json']=={'x':1}


def test_scenario_inventory():
    row={'method':'POST','path':'/','json':{'x':1},'expected':200}
    assert len(scenario_inventory([row]))==1


def test_scenario_expected():
    row={'method':'POST','path':'/','json':{'x':1},'expected':200}
    assert scenario_expected([row])==(200,)


def test_scenario_assert():
    row={'method':'POST','path':'/','json':{'x':1},'expected':200}
    assert scenario_assert([httpx.Response(200)],[row])[0].status_code==200


def test_execute_payload_scenarios():
    row={'method':'POST','path':'/','json':{'x':1},'expected':200}
    assert asyncio.run(execute_payload_scenarios(_app(),[row]))[0].json()=={'x':1}


def test_execute_payload_checked():
    row={'method':'POST','path':'/','json':{'x':1},'expected':200}
    assert asyncio.run(execute_payload_checked(_app(),[row]))[0].status_code==200


def test_execute_payload_waves():
    row={'method':'POST','path':'/','json':{'x':1},'expected':200}
    assert len(asyncio.run(execute_payload_waves(_app(),[[row],[row]])))==2


def test_scenario_assert_json():
    row={'method':'POST','path':'/','json':{'x':1},'expected':200}
    assert scenario_assert_json([httpx.Response(200,json={'x':1})],[{'x':1}])[0].status_code==200


def test_execute_payload_report():
    row={'method':'POST','path':'/','json':{'x':1},'expected':200}
    assert asyncio.run(execute_payload_report(_app(),[row]))['count']==1


def test_scenario_assert_distinct_header():
    row={'method':'POST','path':'/','json':{'x':1},'expected':200}
    assert scenario_assert_distinct_header([httpx.Response(200,headers={'X-ID':'a'})],'X-ID')==('a',)
