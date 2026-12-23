from sqlalchemy import inspect
from itertools import islice

def missing_indexes(db,table,required,*,schema=None,unique_only=False):
    if not isinstance(table,str) or not table or isinstance(required,(str,bytes)) or type(unique_only) is not bool:raise ValueError("Invalid index contract")
    raw=tuple(islice(required,1001))
    if len(raw)>1000:raise ValueError("Too many indexes")
    expected=set()
    for columns in raw:
        if isinstance(columns,(str,bytes)):raise ValueError("Invalid index contract")
        names=tuple(islice(columns,101))
        if not 1<=len(names)<=100 or any(not isinstance(c,str) or not c for c in names) or len(set(names))!=len(names):raise ValueError("Invalid index contract")
        expected.add(names)
    found={tuple(row.get("column_names") or ()) for row in inspect(db.engine).get_indexes(table,schema=schema) if not unique_only or row.get("unique")}
    return sorted(expected-found)

def index_inventory(db,table,*,schema=None):
    return tuple({"name":r["name"],"columns":tuple(r.get("column_names") or ()),"unique":bool(r.get("unique"))} for r in inspect(db.engine).get_indexes(table,schema=schema))

def index_prefix_covered(db,table,columns,*,schema=None,unique_only=False):
    columns=tuple(columns)
    if not columns or any(not isinstance(c,str) or not c for c in columns): raise ValueError("Invalid prefix")
    return any(row["columns"][:len(columns)]==columns and (not unique_only or row["unique"]) for row in index_inventory(db,table,schema=schema))

def index_missing_prefixes(db,table,required,**options):
    rows=tuple(islice(required,1001))
    if len(rows)>1000: raise ValueError("Too many prefixes")
    return tuple(tuple(c) for c in rows if not index_prefix_covered(db,table,c,**options))

def index_redundant_prefixes(db,table,*,schema=None):
    rows=index_inventory(db,table,schema=schema)
    return tuple((a["name"],b["name"]) for a in rows for b in rows if a is not b and not a["unique"] and a["columns"] and len(a["columns"])<len(b["columns"]) and b["columns"][:len(a["columns"])]==a["columns"])

def index_columns_by_name(db,table,name,*,schema=None):
    for row in index_inventory(db,table,schema=schema):
        if row["name"]==name: return row["columns"]
    raise KeyError(name)

def index_unique_names(db,table,*,schema=None):
    return tuple(r["name"] for r in index_inventory(db,table,schema=schema) if r["unique"])

def index_coverage_report(db,table,required,**options):
    rows=tuple(islice(required,1001))
    if len(rows)>1000: raise ValueError("Too many prefixes")
    missing=index_missing_prefixes(db,table,rows,**options)
    return {"required":len(rows),"covered":len(rows)-len(missing),"missing":missing}

def index_require_prefixes(db,table,required,**options):
    report=index_coverage_report(db,table,required,**options)
    if report["missing"]: raise ValueError("Index prefix contract mismatch")
    return report

def index_inventory_diff(before,after):
    a={r["name"]:r for r in before}; b={r["name"]:r for r in after}
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def index_schema_inventory(db,*,schema=None):
    return {table:index_inventory(db,table,schema=schema) for table in inspect(db.engine).get_table_names(schema=schema)}
