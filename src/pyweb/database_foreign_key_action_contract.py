from sqlalchemy import inspect
def verify_actions(db,table,expected,*,schema=None):
    actual={}
    for fk in inspect(db.engine).get_foreign_keys(table,schema=schema):
        key=tuple(fk["constrained_columns"])
        if key in actual:raise ValueError("Ambiguous foreign key")
        options=fk.get("options") or {}
        actual[key]={"ondelete":str(options.get("ondelete","NO ACTION")).upper(),"onupdate":str(options.get("onupdate","NO ACTION")).upper()}
    for columns,actions in expected.items():
        if tuple(columns) not in actual or any(actual[tuple(columns)].get(k)!=v.upper() for k,v in actions.items()):raise ValueError("Foreign key action mismatch")
    return actual
