from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.nested_validation import Object, Field, Each
from pyweb.precognition_nested import NestedLiveForm

def test_nested_preview_paths_and_final_validation():
    form=NestedLiveForm(Object({'items':Each(Object({'qty':Field('integer|min:1')})),
                                'email':Field('email')}))
    app=FastAPI()
    app.include_router(form.router(lambda:1,lambda *_:True))
    @app.post('/submit')
    def submit(data:dict):return form.validate_http(data)
    h={'Precognition':'true','Precognition-Validate-Only':'items'}
    with TestClient(app) as c:
        good={'items':[{'qty':2}]}
        assert c.post('/validate',json=good,headers=h).status_code==204
        r=c.post('/validate',json={'items':[{'qty':0}]},headers=h)
        assert r.status_code==422 and 'items.0.qty' in r.json()['errors']
        assert c.post('/submit',json=good).status_code==422
        assert c.post('/submit',json={**good,'email':'a@example.org'}).status_code==200
        assert c.post('/validate',json=good,headers={**h,'Precognition-Validate-Only':'items.0.qty'}).status_code==400
