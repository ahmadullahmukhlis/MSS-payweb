from sqlalchemy import inspect
from collections.abc import Mapping

def verify_lengths(db,table,expected,*,schema=None,minimum=False):
    if not isinstance(table,str) or not 1<=len(table)<=256 or not isinstance(expected,Mapping) or len(expected)>1000 or type(minimum) is not bool or any(not isinstance(n,str) or not n or type(v) is not int or not 1<=v<2**63 for n,v in expected.items()):raise ValueError("Invalid expected length")
    columns={c["name"]:getattr(c["type"],"length",None) for c in inspect(db.engine).get_columns(table,schema=schema)}
    for name,length in expected.items():
        actual=columns.get(name)
        if type(actual) is not int or (actual<length if minimum else actual!=length):raise ValueError("Column length mismatch: "+name)
    return {n:columns[n] for n in expected}
