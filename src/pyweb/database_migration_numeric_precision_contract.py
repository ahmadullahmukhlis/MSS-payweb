from sqlalchemy import inspect,Numeric
from collections.abc import Mapping

def verify_precision(db,table,expected,*,schema=None,minimum=False):
    if not isinstance(table,str) or not table or not isinstance(expected,Mapping) or len(expected)>1000 or type(minimum) is not bool:raise ValueError("Invalid precision contract")
    for name,pair in expected.items():
        if not isinstance(name,str) or not name or not isinstance(pair,(tuple,list)) or len(pair)!=2:raise ValueError("Invalid precision contract")
        p,s=pair
        if type(p) is not int or type(s) is not int or not 0<=s<=p or not 1<=p<=10000:raise ValueError("Invalid precision contract")
    columns={c["name"]:c["type"] for c in inspect(db.engine).get_columns(table,schema=schema)}
    result={}
    for name,(p,s) in expected.items():
        c=columns.get(name)
        if not isinstance(c,Numeric) or type(c.precision) is not int or type(c.scale) is not int:raise ValueError("Numeric declaration mismatch: "+name)
        actual=(c.precision,c.scale)
        if minimum:
            matches=c.scale>=s and c.precision-c.scale>=p-s
        else:matches=actual==(p,s)
        if not matches:raise ValueError("Numeric declaration mismatch: "+name)
        result[name]=actual
    return result
