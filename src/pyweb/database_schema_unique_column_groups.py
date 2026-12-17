from sqlalchemy import inspect
def unique_groups(db,table,*,schema=None):
    inspector=inspect(db.engine)
    groups=set()
    for row in inspector.get_unique_constraints(table,schema=schema):
        columns=row.get("column_names") or []
        if columns and all(isinstance(c,str) for c in columns):groups.add(frozenset(columns))
    for row in inspector.get_indexes(table,schema=schema):
        columns=row.get("column_names") or []
        options=row.get("dialect_options") or {}
        if row.get("unique") and not any(k.endswith("_where") for k in options) and columns and all(isinstance(c,str) for c in columns):groups.add(frozenset(columns))
    return groups
def require_unique_groups(db,table,expected,*,schema=None):
    if not {frozenset(group) for group in expected}<=unique_groups(db,table,schema=schema):raise ValueError("Missing unique column group")
    return True

def normalize_groups(groups):
    from itertools import islice
    result=set()
    for group in islice(groups,1001):
        if not isinstance(group,(list,tuple,set,frozenset)) or not 1<=len(group)<=100 or any(not isinstance(c,str) or not c for c in group) or len(set(group))!=len(group):raise ValueError("Invalid unique group")
        item=frozenset(group)
        if item in result:raise ValueError("Duplicate unique group")
        result.add(item)
        if len(result)>1000:raise ValueError("Too many groups")
    return result

def canonical_groups(groups):
    return tuple(sorted(tuple(sorted(g)) for g in normalize_groups(groups)))

def missing_groups(expected,actual):
    return canonical_groups(normalize_groups(expected)-normalize_groups(actual))

def extra_groups(expected,actual):
    return missing_groups(actual,expected)

def single_unique_columns(groups):
    return tuple(g[0] for g in canonical_groups(groups) if len(g)==1)

def composite_groups(groups):
    return tuple(g for g in canonical_groups(groups) if len(g)>1)

def groups_containing(groups,column):
    return tuple(g for g in canonical_groups(groups) if column in g)

def has_exact_group(groups,columns):
    target=normalize_groups([columns])
    return target<=normalize_groups(groups)

def unique_group_report(db,table,expected,*,schema=None):
    wanted=normalize_groups(expected)
    actual=unique_groups(db,table,schema=schema)
    return {"actual":canonical_groups(actual),"missing":missing_groups(wanted,actual),"extra":extra_groups(wanted,actual)}

def require_exact_groups(db,table,expected,*,schema=None):
    report=unique_group_report(db,table,expected,schema=schema)
    if report["missing"] or report["extra"]:raise ValueError("Unique group mismatch")
    return report

