from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from itertools import islice

def check_connections(registry,*,names,optional=()):
    def selection(values):
        if isinstance(values,(str,bytes)):raise ValueError("Expected connection collection")
        rows=tuple(islice(values,33))
        if len(rows)>32 or any(not isinstance(n,str) or not 1<=len(n)<=200 for n in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid connection list")
        return rows
    names,optional=selection(names),selection(optional)
    if not names or not set(optional)<=set(names):raise ValueError("Invalid connection list")
    result={}
    for name in names:
        try:
            with registry.connection(name).engine.connect() as conn:conn.execute(text("SELECT 1"))
        except (SQLAlchemyError,KeyError):result[name]=False
        else:result[name]=True
    return {"ready":all(ok for name,ok in result.items() if name not in optional),"connections":result}
