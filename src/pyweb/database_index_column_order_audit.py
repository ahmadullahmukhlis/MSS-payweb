from sqlalchemy import inspect
def missing_indexes(db,table,required,*,schema=None):
    expected={tuple(columns) for columns in required}
    if any(not columns or any(not isinstance(c,str) or not c for c in columns) for columns in expected):raise ValueError("Invalid index contract")
    found={tuple(row.get("column_names") or ()) for row in inspect(db.engine).get_indexes(table,schema=schema)}
    return sorted(expected-found)
