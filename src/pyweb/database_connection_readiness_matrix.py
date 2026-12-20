from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from itertools import islice

def check_connections(registry,*,names,required=None):
    def inventory(items):
        if isinstance(items,(str,bytes)):raise ValueError("Expected connection inventory")
        try: rows=tuple(islice(items,33))
        except TypeError as exc:raise ValueError("Invalid connection inventory") from exc
        if not 1<=len(rows)<=32 or any(not isinstance(n,str) or not n.strip() or not n.isprintable() or len(n)>128 for n in rows) or len(set(rows))!=len(rows):
            raise ValueError("Invalid connection list")
        return rows
    names=inventory(names)
    mandatory=names if required is None else inventory(required)
    if not set(mandatory)<=set(names):raise ValueError("Unknown required connection")
    result={}
    for name in names:
        try:
            with registry.connection(name).engine.connect() as conn:conn.execute(text("SELECT 1"))
        except (SQLAlchemyError,KeyError):result[name]=False
        else:result[name]=True
    return {"ready":all(result[n] for n in mandatory),"connections":result}
