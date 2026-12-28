from types import SimpleNamespace
from sqlalchemy import select,literal
from pyweb.orm_query_exists import query_count,require_one,optional_one

def test_fetch_order_preserved():
    closed=[]
    class Result:
        def scalar_one(self):return 1
        def close(self):closed.append(True)
    def execute(stmt):
        assert "ORDER BY" in str(stmt) and "FETCH FIRST" in str(stmt)
        return Result()
    assert query_count(SimpleNamespace(execute=execute),select(literal(1)).order_by(literal(1)).fetch(1))==1
    assert closed==[True]

def test_scalar_result_cleanup():
    closed=[]
    class Result:
        def scalar_one(self):return 1
        def scalar_one_or_none(self):return None
        def close(self):closed.append(True)
    s=SimpleNamespace(execute=lambda stmt:Result())
    assert require_one(s,None)==1
    assert optional_one(s,None) is None
    assert closed==[True,True]
