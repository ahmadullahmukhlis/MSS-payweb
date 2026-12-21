from sqlalchemy import inspect

def index_inventory(db,table,*,schema=None):
    if not isinstance(table,str) or not table:raise ValueError("Table required")
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    indexes=inspector.get_indexes(table,schema=schema)
    return [{"name":row["name"],"columns":list(row.get("column_names",[])),"unique":bool(row.get("unique"))} for row in sorted(indexes,key=lambda row:row["name"])]

def index_names(rows):
    return tuple(row["name"] for row in rows)

def unique_indexes(rows):
    return tuple(row for row in rows if row["unique"] is True)

def indexes_for_column(rows,column):
    return tuple(row["name"] for row in rows if column in row["columns"])

def leading_indexes(rows,columns):
    columns=tuple(columns)
    if not columns:raise ValueError("Expected columns")
    return tuple(row["name"] for row in rows if tuple(row["columns"][:len(columns)])==columns)

def exact_indexes(rows,columns,*,unique=None):
    columns=tuple(columns)
    if not columns or (unique is not None and type(unique) is not bool):raise ValueError("Invalid index selection")
    return tuple(row["name"] for row in rows if tuple(row["columns"])==columns and (unique is None or row["unique"] is unique))

def unindexed_columns(rows,columns):
    covered={col for row in rows for col in row["columns"]}
    return tuple(dict.fromkeys(col for col in columns if col not in covered))

def duplicate_index_groups(rows):
    groups={}
    for row in rows:
        if None in row["columns"]:continue
        groups.setdefault((tuple(row["columns"]),row["unique"]),[]).append(row["name"])
    return tuple(tuple(sorted(names)) for names in groups.values() if len(names)>1)

def index_report(db,table,*,schema=None):
    rows=index_inventory(db,table,schema=schema)
    return {"indexes":rows,"count":len(rows),"unique_count":len(unique_indexes(rows)),"duplicate_column_groups":duplicate_index_groups(rows)}

def missing_index_names(rows,required):
    return tuple(sorted(set(required)-set(index_names(rows))))

def require_index_prefix(db,table,columns,*,schema=None):
    found=leading_indexes(index_inventory(db,table,schema=schema),columns)
    if not found:raise ValueError("Required index prefix missing")
    return found

def validate_index_rows(rows):
    from itertools import islice
    rows=tuple(islice(rows,1001))
    if len(rows)>1000 or any(not isinstance(r,dict) or set(r)!={'name','columns','unique'} or not isinstance(r['name'],str) or not r['name'] or not isinstance(r['columns'],(list,tuple)) or not r['columns'] or any(v is not None and not isinstance(v,str) for v in r['columns']) or type(r['unique']) is not bool for r in rows): raise ValueError('Invalid index inventory')
    if len(set(index_names(rows)))!=len(rows): raise ValueError('Duplicate index name')
    return tuple({'name':r['name'],'columns':list(r['columns']),'unique':r['unique']} for r in rows)

def index_by_name(rows,name):
    return {r['name']:r for r in validate_index_rows(rows)}[name]

def index_column_coverage(rows):
    return tuple(sorted({c for r in validate_index_rows(rows) for c in r['columns'] if c is not None}))

def index_composite_names(rows):
    return tuple(r['name'] for r in validate_index_rows(rows) if len(r['columns'])>1)

def index_unique_names(rows):
    return index_names(unique_indexes(validate_index_rows(rows)))

def index_inventory_digest(rows):
    import json,hashlib
    return hashlib.sha256(json.dumps(sorted(validate_index_rows(rows),key=lambda r:r['name']),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def index_inventory_diff(before,after):
    a,b=({r['name']:r for r in validate_index_rows(v)} for v in (before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def index_require_unique(rows,columns):
    found=exact_indexes(validate_index_rows(rows),columns,unique=True)
    if not found: raise ValueError('Required unique index missing')
    return found

def index_prefix_coverage(rows,requirements):
    rows=validate_index_rows(rows)
    if not isinstance(requirements,dict) or len(requirements)>100: raise ValueError('Invalid requirements')
    return {k:leading_indexes(rows,v) for k,v in requirements.items()}

def index_require_prefixes(rows,requirements):
    report=index_prefix_coverage(rows,requirements)
    if any(not v for v in report.values()): raise ValueError('Index coverage missing')
    return report
