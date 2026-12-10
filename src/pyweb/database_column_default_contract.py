from sqlalchemy import inspect
def verify_defaults(db,table,expected,*,schema=None):
    columns={row["name"]:row.get("default") for row in inspect(db.engine).get_columns(table,schema=schema)}
    for name,default in expected.items():
        if name not in columns or columns[name]!=default:raise ValueError("Server default mismatch: "+name)
    return {name:columns[name] for name in expected}
