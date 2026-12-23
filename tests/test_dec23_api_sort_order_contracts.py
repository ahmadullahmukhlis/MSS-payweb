import pytest
from sqlalchemy import Table, Column, Integer, MetaData, select
from pyweb import api_sort_parameters as s

def test_sort_contracts():
    allowed = ["id","score","name"]
    assert s.sort_prepend("id,score","-score",allowed) == "-score,id"
    assert s.sort_set_direction("id,score","score",allowed,descending=True) == "id,-score"
    assert s.sort_move("id,score,name","name",0,allowed) == "name,id,score"
    assert s.sort_is_prefix("-score,id","-score",allowed)
    assert len(s.sort_require_fields("id,score",["id"],allowed)) == 2
    assert s.sort_conflicts("id,-score","-id,score",allowed) == ("id","score")
    table = Table("dec23_sort",MetaData(),Column("id",Integer),Column("score",Integer))
    columns = {"id":table.c.id,"score":table.c.score}
    assert [str(x) for x in s.sort_sql_order("-score,id",columns)] == ["dec23_sort.score DESC","dec23_sort.id ASC"]
    stmt = s.sort_apply_statement(select(table).order_by(table.c.id),"-score",columns,replace=True)
    assert "ORDER BY dec23_sort.score DESC" in str(stmt)
    rows = [{"id":1,"score":None},{"id":2,"score":2},{"id":3,"score":3}]
    assert [r["id"] for r in s.sort_records_nulls_last(rows,"-score",allowed)] == [3,2,1]
    assert s.sort_equivalent("id, score","id,score",allowed)
    with pytest.raises(ValueError):
        s.sort_move("id","id",1,allowed)
    with pytest.raises(ValueError):
        s.sort_require_fields("id",["score"],allowed)
