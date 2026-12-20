from sqlalchemy import inspect
from itertools import islice

def check_inventory(db,table,*,schema=None):
    if not isinstance(table,str) or not 1<=len(table)<=256:raise ValueError("Invalid table")
    return sorted(({"name":row.get("name"),"expression":row.get("sqltext")} for row in inspect(db.engine).get_check_constraints(table,schema=schema)),key=lambda row:(row["name"] or "",row["expression"] or ""))

def require_checks(db,table,names,*,schema=None,exact=False):
    if isinstance(names,(str,bytes)) or type(exact) is not bool:raise ValueError("Invalid check contract")
    raw=tuple(islice(names,1001))
    if len(raw)>1000 or any(not isinstance(n,str) or not n for n in raw):raise ValueError("Invalid check names")
    found={row["name"] for row in check_inventory(db,table,schema=schema)}
    expected=set(raw)
    if expected-found or (exact and found-expected):raise ValueError("Check constraint contract not met")
    return True
