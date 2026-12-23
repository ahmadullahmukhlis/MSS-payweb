from sqlalchemy import inspect
from collections.abc import Mapping

def nullability_mismatches(db,table,expected,*,schema=None,exact=False):
    if not isinstance(table,str) or not 1<=len(table)<=256 or not isinstance(expected,Mapping) or len(expected)>1000 or type(exact) is not bool or any(not isinstance(k,str) or not k or type(v) is not bool for k,v in expected.items()):raise ValueError("Invalid nullability contract")
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    columns={c["name"]:c for c in inspector.get_columns(table,schema=schema)}
    result={name:{"expected":nullable,"actual":columns[name].get("nullable") if name in columns else None} for name,nullable in expected.items() if name not in columns or columns[name].get("nullable")!=nullable}
    if exact:
        for name in sorted(columns.keys()-expected.keys()):result[name]={"expected":None,"actual":columns[name].get("nullable")}
    return result

def column_nullability(db,table,*,schema=None):
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    return {c["name"]:c.get("nullable") for c in inspector.get_columns(table,schema=schema)}

def nullable_names(columns):
    return tuple(sorted(n for n,v in columns.items() if v is True))

def nonnull_names(columns):
    return tuple(sorted(n for n,v in columns.items() if v is False))

def unknown_nullability(columns):
    return tuple(sorted(n for n,v in columns.items() if type(v) is not bool))

def missing_columns(columns,expected):
    return tuple(sorted(set(expected)-set(columns)))

def nullability_changes(previous,current):
    return {n:{"before":previous[n],"after":current[n]} for n in sorted(previous.keys() & current.keys()) if previous[n] is not current[n]}

def nullability_summary(columns):
    return {"nullable":nullable_names(columns),"nonnull":nonnull_names(columns),"unknown":unknown_nullability(columns)}

def require_nullability(db,table,expected,*,schema=None):
    mismatches=nullability_mismatches(db,table,expected,schema=schema)
    if mismatches:raise ValueError("Schema nullability mismatch")
    return True

def nullability_report(db,table,*,schema=None):
    columns=column_nullability(db,table,schema=schema)
    return {"columns":columns,**nullability_summary(columns)}

def tightened_columns(previous,current):
    return tuple(sorted(n for n in previous.keys() & current.keys() if previous[n] is True and current[n] is False))

def nullability_contract(columns):
    if not isinstance(columns,Mapping) or not 1<=len(columns)<=1000 or any(not isinstance(k,str) or not k or type(v) is not bool for k,v in columns.items()):raise ValueError('Invalid nullability contract')
    return dict(columns)

def nullability_contracts(tables):
    if not isinstance(tables,Mapping) or not 1<=len(tables)<=100 or any(not isinstance(k,str) or not k for k in tables):raise ValueError('Invalid tables')
    return {k:nullability_contract(v) for k,v in tables.items()}

def nullability_batch_audit(db,tables,*,schema=None,exact=False):
    contracts=nullability_contracts(tables)
    if type(exact) is not bool:raise ValueError('Invalid exact policy')
    return {table:nullability_mismatches(db,table,expected,schema=schema,exact=exact) for table,expected in contracts.items()}

def nullability_batch_require(db,tables,**options):
    report=nullability_batch_audit(db,tables,**options)
    if any(report.values()):raise ValueError('Schema nullability mismatch')
    return report

def nullability_batch_snapshot(db,tables,*,schema=None):
    if not isinstance(tables,(tuple,list)) or not 1<=len(tables)<=100 or any(not isinstance(t,str) or not t for t in tables) or len(set(tables))!=len(tables):raise ValueError('Invalid table inventory')
    return {table:column_nullability(db,table,schema=schema) for table in tables}

def nullability_snapshot_changes(before,after):
    if not isinstance(before,Mapping) or not isinstance(after,Mapping) or before.keys()!=after.keys():raise ValueError('Table inventory differs')
    return {table:{'added':tuple(sorted(after[table].keys()-before[table].keys())),'removed':tuple(sorted(before[table].keys()-after[table].keys())),'changed':nullability_changes(before[table],after[table])} for table in before}

def nullability_tightening_plan(before,after):
    diff=nullability_snapshot_changes(before,after)
    return {table:tuple(k for k,v in row['changed'].items() if v['before'] is True and v['after'] is False) for table,row in diff.items()}

def nullability_require_no_tightening(before,after):
    plan=nullability_tightening_plan(before,after)
    if any(plan.values()):raise ValueError('Unreviewed nullability tightening')
    return plan

def nullability_require_known(db,tables,*,schema=None):
    snapshot=nullability_batch_snapshot(db,tables,schema=schema)
    if any(unknown_nullability(v) for v in snapshot.values()):raise ValueError('Unknown nullability')
    return snapshot

def nullability_batch_report(db,tables,**options):
    rows=nullability_batch_audit(db,tables,**options)
    return {'tables':len(rows),'mismatch_count':sum(map(len,rows.values())),'valid':not any(rows.values()),'mismatches':rows}
