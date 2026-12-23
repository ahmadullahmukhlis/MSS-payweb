import sqlite3
from contextlib import closing

def _quote(name):
    if not isinstance(name,str) or not name or '\x00' in name: raise ValueError('Invalid identifier')
    return '"'+name.replace('"','""')+'"'

def _rows(connection,sql,parameters=()):
    with closing(connection.cursor()) as cursor:
        cursor.row_factory=None
        cursor.execute(sql,parameters)
        return cursor.fetchall()

def schema_tables(connection):
    return [r[0] for r in _rows(connection,"SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]


def schema_views(connection):
    return [r[0] for r in _rows(connection,"SELECT name FROM sqlite_schema WHERE type='view' ORDER BY name")]


def schema_columns(connection,table):
    return [{'name':r[1],'type':r[2],'notnull':bool(r[3]),'default':r[4],'pk':r[5]} for r in _rows(connection,'PRAGMA table_info('+_quote(table)+')')]


def schema_primary_key(connection,table):
    return [c['name'] for c in sorted(schema_columns(connection,table),key=lambda c:c['pk']) if c['pk']]


def schema_indexes(connection,table):
    return [{'name':r[1],'unique':bool(r[2]),'origin':r[3],'partial':bool(r[4])} for r in _rows(connection,'PRAGMA index_list('+_quote(table)+')')]


def schema_index_columns(connection,index):
    return [r[2] for r in _rows(connection,'PRAGMA index_info('+_quote(index)+')')]


def schema_foreign_keys(connection,table):
    return [{'id':r[0],'sequence':r[1],'table':r[2],'from':r[3],'to':r[4],'on_update':r[5],'on_delete':r[6]} for r in _rows(connection,'PRAGMA foreign_key_list('+_quote(table)+')')]


def schema_definition(connection,name):
    rows=_rows(connection,'SELECT sql FROM sqlite_schema WHERE name=?',(name,))
    return rows[0][0] if rows else None


def schema_missing_tables(connection,required):
    return sorted(set(required)-set(schema_tables(connection)))


def schema_snapshot(connection):
    return {t:{'columns':schema_columns(connection,t),'primary_key':schema_primary_key(connection,t),'indexes':schema_indexes(connection,t),'foreign_keys':schema_foreign_keys(connection,t)} for t in schema_tables(connection)}

def schema_snapshot_digest(connection):
    import hashlib,json
    return hashlib.sha256(json.dumps(schema_snapshot(connection),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def schema_table_changes(before,after):
    return {"added":tuple(sorted(after.keys()-before.keys())),"removed":tuple(sorted(before.keys()-after.keys())),"changed":tuple(sorted(k for k in before.keys()&after.keys() if before[k]!=after[k]))}

def schema_column_changes(before,after):
    a={r["name"]:r for r in before};b={r["name"]:r for r in after}
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def schema_index_inventory(connection,table):
    return tuple({**row,"columns":schema_index_columns(connection,row["name"])} for row in schema_indexes(connection,table))

def schema_require_columns(connection,table,columns):
    actual={r["name"] for r in schema_columns(connection,table)}
    if not isinstance(columns,(tuple,list)) or not columns or not set(columns)<=actual: raise ValueError("Required column missing")
    return tuple(columns)

def schema_require_primary_key(connection,table,columns):
    if not isinstance(columns,(tuple,list)) or not columns or list(columns)!=schema_primary_key(connection,table): raise ValueError("Primary key mismatch")
    return tuple(columns)

def schema_require_index(connection,table,columns,*,unique=False):
    if type(unique) is not bool or not isinstance(columns,(tuple,list)) or not columns: raise ValueError("Invalid index")
    for row in schema_index_inventory(connection,table):
        if row["columns"]==list(columns) and not row["partial"] and (not unique or row["unique"]): return row
    raise ValueError("Required index missing")

def schema_compatibility(before,after):
    tables=schema_table_changes(before,after)
    columns={t:schema_column_changes(before[t]["columns"],after[t]["columns"]) for t in before.keys()&after.keys()}
    keys=tuple(sorted(t for t in columns if before[t]["primary_key"]!=after[t]["primary_key"]))
    return {"tables":tables,"columns":columns,"primary_key_changes":keys,"compatible":not tables["removed"] and not keys and all(not v["removed"] and not v["changed"] for v in columns.values())}

def schema_require_compatible(before,after):
    report=schema_compatibility(before,after)
    if not report["compatible"]: raise ValueError("Schema compatibility failure")
    return report

def schema_trigger_inventory(connection):
    return tuple({"name":r[0],"table":r[1]} for r in _rows(connection,"SELECT name,tbl_name FROM sqlite_schema WHERE type='trigger' ORDER BY name"))
