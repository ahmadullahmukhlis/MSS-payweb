from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

def check_connections(registry,*,names):
    names=tuple(names)
    if not names or len(names)>32 or len(set(names))!=len(names):raise ValueError("Invalid connection list")
    result={}
    for name in names:
        try:
            with registry.connection(name).engine.connect() as conn:conn.execute(text("SELECT 1"))
        except (SQLAlchemyError,KeyError):result[name]=False
        else:result[name]=True
    return {"ready":all(result.values()),"connections":result}
