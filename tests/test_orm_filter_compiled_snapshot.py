from sqlalchemy import table,column,select
from pyweb.orm_query_filter_operators import filter_compile

def test_compiled_filter_snapshot():
    source=table("items",column("id"),column("other"))
    columns={"id":source.c.id}
    ids=[1,2]
    compile_filter=filter_compile(columns,[("id","in",ids)],{"id":["in"]})
    ids.append(3)
    columns["id"]=source.c.other
    stmt=compile_filter(select(source))
    assert "items.id IN" in str(stmt)
    assert list(stmt.compile().params.values())==[[1,2]]
