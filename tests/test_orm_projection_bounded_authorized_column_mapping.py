from itertools import repeat
from sqlalchemy import table,column,select
from pyweb.orm_query_projection import project_columns,projection_authorized
import pytest

def test_projection_snapshot():
    source=table("items",column("name"),column("secret"))
    columns={"name":source.c.name}
    def authorize(actor,field):
        columns[field]=source.c.secret
        return True
    stmt=projection_authorized(select(source),columns,["name"],actor="owner",authorize=authorize)
    assert list(stmt.selected_columns.keys())==["name"]
    with pytest.raises(ValueError):project_columns(select(source),columns,repeat("name"))
