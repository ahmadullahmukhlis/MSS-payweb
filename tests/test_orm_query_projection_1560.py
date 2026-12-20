import pytest
from sqlalchemy import table,column,select
from pyweb.orm_query_projection import project_columns
def test_projection():
    t=table("items",column("id"),column("name"))
    cols={"id":t.c.id,"name":t.c.name}
    assert list(project_columns(select(t),cols,["id"]).selected_columns.keys())==["id"]
    assert list(project_columns(select(t),cols,["name","id"]).selected_columns.keys())==["name","id"]
    with pytest.raises(ValueError): project_columns(select(t),cols,[])
    with pytest.raises(ValueError): project_columns(select(t),cols,["secret"])
    with pytest.raises(ValueError): project_columns(select(t),cols,["id","id"])
