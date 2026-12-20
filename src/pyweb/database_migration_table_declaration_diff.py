from sqlalchemy import inspect,MetaData
def compare_columns(db,metadata,*,schema=None,max_tables=100,include_extra_tables=False,max_columns=1000):
    if not isinstance(metadata,MetaData) or type(max_tables) is not int or not 1<=max_tables<=1000 or type(max_columns) is not int or not 1<=max_columns<=10000 or type(include_extra_tables) is not bool:
        raise ValueError("Invalid table policy")
    tables=[table for table in metadata.tables.values() if table.schema==schema]
    if len(tables)>max_tables:raise ValueError("Table limit exceeded")
    if any(len(table.c)>max_columns for table in tables):raise ValueError("Column limit exceeded")
    inspector=inspect(db.engine)
    existing=set(inspector.get_table_names(schema=schema))
    differences=[]
    for table in sorted(tables,key=lambda item:item.name):
        if table.name not in existing:
            differences.append({"table":table.name,"missing_table":True})
            continue
        expected={column.name for column in table.c}
        actual={column["name"] for column in inspector.get_columns(table.name,schema=schema)}
        if len(actual)>max_columns:raise ValueError("Column limit exceeded")
        missing=sorted(expected-actual)
        extra=sorted(actual-expected)
        if missing or extra:differences.append({"table":table.name,"missing_columns":missing,"extra_columns":extra})
    if include_extra_tables:
        if len(existing)>max_tables:raise ValueError("Table limit exceeded")
        differences.extend({"table":name,"extra_table":True} for name in sorted(existing-{table.name for table in tables}))
    return differences

def declared_tables(metadata,*,schema=None,max_tables=100):
    if type(max_tables) is not int or not 1<=max_tables<=1000:
        raise ValueError("Invalid table limit")
    names=tuple(sorted(t.name for t in metadata.tables.values() if t.schema==schema))
    if len(names)>max_tables:
        raise ValueError("Table limit exceeded")
    return names

def existing_tables(db,*,schema=None):
    return tuple(sorted(inspect(db.engine).get_table_names(schema=schema)))

def missing_tables(db,metadata,*,schema=None,max_tables=100):
    return tuple(sorted(set(declared_tables(metadata,schema=schema,max_tables=max_tables))-set(existing_tables(db,schema=schema))))

def extra_tables(db,metadata,*,schema=None,max_tables=100):
    return tuple(sorted(set(existing_tables(db,schema=schema))-set(declared_tables(metadata,schema=schema,max_tables=max_tables))))

def missing_columns(differences):
    return {r["table"]:tuple(r.get("missing_columns",())) for r in differences if r.get("missing_columns")}

def extra_columns(differences):
    return {r["table"]:tuple(r.get("extra_columns",())) for r in differences if r.get("extra_columns")}

def drift_summary(differences):
    rows=tuple(differences)
    return {"affected_tables":len(rows),"missing_tables":sum(r.get("missing_table") is True for r in rows),"missing_columns":sum(len(r.get("missing_columns",())) for r in rows),"extra_columns":sum(len(r.get("extra_columns",())) for r in rows)}

def schema_report(db,metadata,*,schema=None,max_tables=100):
    rows=compare_columns(db,metadata,schema=schema,max_tables=max_tables)
    return {"differences":rows,"summary":drift_summary(rows),"extra_tables":extra_tables(db,metadata,schema=schema,max_tables=max_tables)}

def require_declared_columns(db,metadata,*,schema=None,max_tables=100):
    report=schema_report(db,metadata,schema=schema,max_tables=max_tables)
    if report["summary"]["missing_tables"] or report["summary"]["missing_columns"]:
        raise ValueError("Required schema declarations missing")
    return report

def require_schema_match(db,metadata,*,schema=None,max_tables=100):
    report=schema_report(db,metadata,schema=schema,max_tables=max_tables)
    if report["differences"] or report["extra_tables"]:
        raise ValueError("Schema name drift detected")
    return report
