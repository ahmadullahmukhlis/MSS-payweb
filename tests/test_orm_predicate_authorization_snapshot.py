from sqlalchemy import literal
from pyweb import orm_query_tap as tap
from pyweb import database

def test_policy_cannot_replace_predicate(monkeypatch):
    class Query:
        model=object
        def filter(self,*conditions):return conditions
    monkeypatch.setattr(database,"Query",Query)
    selection={"a":[1]}
    registry={"a":lambda model,values:literal(values[0])==1}
    def authorize(actor,name):
        selection["a"][0]=99
        registry["a"]=lambda model,values:literal(99)==1
        return True
    result=tap.query_where_registry_authorized(Query(),registry,selection,actor="owner",authorize=authorize)
    assert list(result[0].compile().params.values())==[1,1]
