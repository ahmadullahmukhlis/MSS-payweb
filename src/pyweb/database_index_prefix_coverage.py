"""Inspect physical indexes for required ordered leading-column coverage."""
from .database_index_inventory import index_inventory

def index_coverage(db,table,requirements,*,schema=None):
    if not isinstance(requirements,dict) or not 1<=len(requirements)<=100:
        raise ValueError("Invalid index requirements")
    for name,columns in requirements.items():
        if not isinstance(name,str) or not name or not isinstance(columns,(tuple,list)) or not 1<=len(columns)<=32 or any(not isinstance(c,str) or not c for c in columns) or len(set(columns))!=len(columns):
            raise ValueError("Invalid column prefix")
    indexes=index_inventory(db,table,schema=schema)
    covered={}
    missing=[]
    for name,columns in requirements.items():
        matches=tuple(row["name"] for row in indexes if row["columns"][:len(columns)]==list(columns))
        if matches:
            covered[name]=matches
        else:
            missing.append(name)
    return {"covered":covered,"missing":tuple(missing)}


def index_prefixes(columns):
    if not isinstance(columns,(tuple,list)) or not 1<=len(columns)<=32 or any(not isinstance(k,str) or not k for k in columns) or len(set(columns))!=len(columns): raise ValueError('Invalid columns')
    return tuple(tuple(columns[:i]) for i in range(1,len(columns)+1))


def index_prefix_map(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>1000: raise ValueError('Invalid indexes')
    result={}
    for row in rows:
        if None in row['columns']: continue
        for prefix in index_prefixes(row['columns']): result.setdefault(prefix,[]).append(row['name'])
    return {k:tuple(v) for k,v in result.items()}


def index_prefix_matches(rows,columns):
    key=index_prefixes(columns)[-1]
    return index_prefix_map(rows).get(key,())


def index_prefix_missing(rows,requirements):
    if not isinstance(requirements,dict) or len(requirements)>100: raise ValueError('Invalid requirements')
    return tuple(k for k,v in requirements.items() if not index_prefix_matches(rows,v))


def index_prefix_redundancy_candidates(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>1000: raise ValueError('Invalid indexes')
    return tuple((a['name'],b['name']) for a in rows for b in rows if a['name']!=b['name'] and a['unique'] is False and None not in a['columns'] and None not in b['columns'] and len(a['columns'])<len(b['columns']) and a['columns']==b['columns'][:len(a['columns'])])


def index_coverage_ratio(report):
    total=len(report['covered'])+len(report['missing'])
    return len(report['covered'])/total if total else None


def require_index_coverage(db,table,requirements,*,schema=None):
    report=index_coverage(db,table,requirements,schema=schema)
    if report['missing']: raise RuntimeError('Index coverage incomplete')
    return report


def index_coverage_batch(db,requirements,*,schema=None):
    if not isinstance(requirements,dict) or len(requirements)>100: raise ValueError('Invalid tables')
    return {k:index_coverage(db,k,v,schema=schema) for k,v in requirements.items()}


def index_coverage_gate(db,requirements,*,schema=None):
    return lambda:all(not r['missing'] for r in index_coverage_batch(db,requirements,schema=schema).values())


def index_coverage_changes(before,after):
    a,b=set(before['covered']),set(after['covered'])
    return {'gained':tuple(sorted(b-a)),'lost':tuple(sorted(a-b))}
