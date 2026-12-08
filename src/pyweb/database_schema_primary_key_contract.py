from sqlalchemy import inspect

def check_primary_keys(db,requirements,*,schema=None):
    inspector=inspect(db.engine)
    problems={}
    for table,columns in requirements.items():
        expected=list(columns)
        if not expected or len(set(expected))!=len(expected):raise ValueError("Invalid primary key contract")
        if not inspector.has_table(table,schema=schema):
            problems[table]={"expected":expected,"actual":None}
            continue
        actual=inspector.get_pk_constraint(table,schema=schema).get("constrained_columns") or []
        if actual!=expected:problems[table]={"expected":expected,"actual":actual}
    return problems
