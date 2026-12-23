from sqlalchemy import inspect
def missing_unique(db,table,required,*,schema=None):
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    expected={frozenset(columns) for columns in required}
    if any(not cols for cols in expected):raise ValueError("Empty unique key")
    actual={frozenset(row.get("column_names") or ()) for row in inspector.get_unique_constraints(table,schema=schema)}
    actual.add(frozenset(inspector.get_pk_constraint(table,schema=schema).get("constrained_columns") or ()))
    return sorted(sorted(cols) for cols in expected-actual)

def unique_inventory(db,table,*,schema=None):
    inspector=inspect(db.engine)
    if not isinstance(table,str) or not inspector.has_table(table,schema=schema): raise ValueError("Unknown table")
    rows=[]
    pk=inspector.get_pk_constraint(table,schema=schema)
    if pk.get("constrained_columns"): rows.append({"name":pk.get("name"),"columns":tuple(pk["constrained_columns"]),"kind":"primary","partial":False})
    for row in inspector.get_unique_constraints(table,schema=schema):
        if row.get("column_names"): rows.append({"name":row.get("name"),"columns":tuple(row["column_names"]),"kind":"constraint","partial":False})
    for row in inspector.get_indexes(table,schema=schema):
        cols=row.get("column_names") or ()
        if row.get("unique") and cols and all(isinstance(c,str) for c in cols):
            partial=any(k.endswith("_where") and v is not None for k,v in (row.get("dialect_options") or {}).items())
            rows.append({"name":row.get("name"),"columns":tuple(cols),"kind":"index","partial":partial})
    return tuple(rows)

def unique_column_groups(db,table,*,schema=None,include_partial=False):
    if type(include_partial) is not bool: raise ValueError("Invalid policy")
    return frozenset(frozenset(r["columns"]) for r in unique_inventory(db,table,schema=schema) if include_partial or not r["partial"])

def unique_require_groups(db,table,required,*,schema=None):
    if not isinstance(required,(list,tuple)) or not 1<=len(required)<=100 or any(not isinstance(cols,(list,tuple)) or not cols or any(not isinstance(c,str) or not c for c in cols) or len(set(cols))!=len(cols) for cols in required): raise ValueError("Invalid unique groups")
    actual=unique_column_groups(db,table,schema=schema)
    missing=tuple(tuple(c) for c in required if frozenset(c) not in actual)
    if missing: raise ValueError("Missing unique groups")
    return True

def unique_ordered_keys(db,table,*,schema=None):
    return tuple(r["columns"] for r in unique_inventory(db,table,schema=schema) if not r["partial"])

def unique_nullable_columns(db,table,*,schema=None):
    inspector=inspect(db.engine)
    nullable={c["name"] for c in inspector.get_columns(table,schema=schema) if c.get("nullable")}
    return tuple({"columns":r["columns"],"nullable":tuple(c for c in r["columns"] if c in nullable)} for r in unique_inventory(db,table,schema=schema) if set(r["columns"])&nullable)

def unique_named_index(db,table,name,*,schema=None):
    return next((r for r in unique_inventory(db,table,schema=schema) if r["kind"]=="index" and r["name"]==name),None)

def unique_schema_report(db,tables,*,schema=None):
    if not isinstance(tables,(list,tuple)) or not 1<=len(tables)<=100 or len(set(tables))!=len(tables): raise ValueError("Invalid tables")
    return {t:unique_inventory(db,t,schema=schema) for t in tables}

def unique_schema_changes(before,after):
    def keys(rows): return {(tuple(r["columns"]),r["kind"],r["partial"]) for r in rows}
    a,b=keys(before),keys(after)
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def unique_require_no_regression(before,after):
    report=unique_schema_changes(before,after)
    if report["removed"]: raise ValueError("Unique constraint regression")
    return report

def unique_require_schema(db,requirements,*,schema=None):
    if not isinstance(requirements,dict) or not 1<=len(requirements)<=100: raise ValueError("Invalid requirements")
    return {t:unique_require_groups(db,t,groups,schema=schema) for t,groups in requirements.items()}
