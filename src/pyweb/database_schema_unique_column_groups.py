from sqlalchemy import inspect
from itertools import islice

def unique_groups(db,table,*,schema=None):
    inspector=inspect(db.engine)
    if not isinstance(table,str) or not table or not inspector.has_table(table,schema=schema): raise ValueError("Unknown table")
    groups=set()
    def add(columns):
        if columns and all(isinstance(c,str) for c in columns): groups.add(frozenset(columns))
    add(inspector.get_pk_constraint(table,schema=schema).get("constrained_columns") or [])
    for row in inspector.get_unique_constraints(table,schema=schema): add(row.get("column_names") or [])
    for row in inspector.get_indexes(table,schema=schema):
        options=row.get("dialect_options") or {}
        if row.get("unique") and not any(k.endswith("_where") and v is not None for k,v in options.items()): add(row.get("column_names") or [])
    return groups

def require_unique_groups(db,table,expected,*,schema=None):
    if isinstance(expected,str): raise ValueError("Invalid unique requirements")
    groups=list(islice(expected,101))
    if not 1<=len(groups)<=100: raise ValueError("Invalid unique requirements")
    wanted=set()
    for group in groups:
        if isinstance(group,str): raise ValueError("Invalid unique column group")
        columns=list(islice(group,33))
        if not 1<=len(columns)<=32 or any(not isinstance(c,str) or not c for c in columns) or len(set(columns))!=len(columns): raise ValueError("Invalid unique column group")
        wanted.add(frozenset(columns))
    if not wanted<=unique_groups(db,table,schema=schema): raise ValueError("Missing unique column group")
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

