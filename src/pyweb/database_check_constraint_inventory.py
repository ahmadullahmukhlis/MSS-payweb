from sqlalchemy import inspect
def check_inventory(db,table,*,schema=None):
    return sorted(({"name":row.get("name"),"expression":row.get("sqltext")} for row in inspect(db.engine).get_check_constraints(table,schema=schema)),key=lambda row:(row["name"] or "",row["expression"] or ""))
def require_checks(db,table,names,*,schema=None):
    found={row["name"] for row in check_inventory(db,table,schema=schema)}
    missing=set(names)-found
    if missing:raise ValueError("Required check constraints missing")
    return True
