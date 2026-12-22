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

def index_workload_contract(requirements):
    if not isinstance(requirements,dict) or not 1<=len(requirements)<=100:raise ValueError("Invalid workload")
    result={}
    for name,row in requirements.items():
        if not isinstance(name,str) or not name or not isinstance(row,dict) or set(row)!={"columns","weight"} or type(row["weight"]) is not int or not 1<=row["weight"]<=1000000:raise ValueError("Invalid workload row")
        result[name]={"columns":index_prefixes(row["columns"])[-1],"weight":row["weight"]}
    return result

def index_workload_report(rows,requirements):
    requirements=index_workload_contract(requirements);prefixes=index_prefix_map(rows)
    covered={k:prefixes[v["columns"]] for k,v in requirements.items() if v["columns"] in prefixes}
    missing=tuple(k for k in requirements if k not in covered)
    total=sum(v["weight"] for v in requirements.values())
    weight=sum(requirements[k]["weight"] for k in covered)
    return {"covered":covered,"missing":missing,"covered_weight":weight,"total_weight":total}

def index_workload_ratio(report):
    from fractions import Fraction
    return Fraction(report["covered_weight"],report["total_weight"])

def index_workload_priority(rows,requirements):
    requirements=index_workload_contract(requirements)
    report=index_workload_report(rows,requirements)
    return tuple(sorted(report["missing"],key=lambda k:(-requirements[k]["weight"],k)))

def index_workload_require(rows,requirements,*,minimum_percent=100):
    if type(minimum_percent) is not int or not 0<=minimum_percent<=100:raise ValueError("Invalid coverage target")
    report=index_workload_report(rows,requirements)
    if report["covered_weight"]*100<minimum_percent*report["total_weight"]:raise RuntimeError("Index workload coverage insufficient")
    return report

def index_workload_audit(db,table,requirements,*,schema=None):
    return index_workload_report(index_inventory(db,table,schema=schema),requirements)

def index_workload_batch(db,requirements,*,schema=None):
    if not isinstance(requirements,dict) or not 1<=len(requirements)<=100:raise ValueError("Invalid table workload")
    return {k:index_workload_audit(db,k,v,schema=schema) for k,v in requirements.items()}

def index_workload_batch_ratio(reports):
    from fractions import Fraction
    total=sum(v["total_weight"] for v in reports.values())
    return Fraction(sum(v["covered_weight"] for v in reports.values()),total) if total else None

def index_workload_regression(before,after):
    return {"gained":tuple(sorted(set(after["covered"])-set(before["covered"]))),"lost":tuple(sorted(set(before["covered"])-set(after["covered"]))),"ratio_delta":index_workload_ratio(after)-index_workload_ratio(before)}

def index_workload_gate(db,requirements,*,schema=None,minimum_percent=100):
    if type(minimum_percent) is not int or not 0<=minimum_percent<=100:raise ValueError("Invalid coverage target")
    def check():
        ratio=index_workload_batch_ratio(index_workload_batch(db,requirements,schema=schema))
        return ratio is not None and ratio*100>=minimum_percent
    return check
