from sqlalchemy import inspect,Numeric
from collections.abc import Mapping

def verify_precision(db,table,expected,*,schema=None,minimum=False):
    if not isinstance(table,str) or not table or not isinstance(expected,Mapping) or len(expected)>1000 or type(minimum) is not bool:raise ValueError("Invalid precision contract")
    for name,pair in expected.items():
        if not isinstance(name,str) or not name or not isinstance(pair,(tuple,list)) or len(pair)!=2:raise ValueError("Invalid precision contract")
        p,s=pair
        if type(p) is not int or type(s) is not int or not 0<=s<=p or not 1<=p<=10000:raise ValueError("Invalid precision contract")
    columns={c["name"]:c["type"] for c in inspect(db.engine).get_columns(table,schema=schema)}
    result={}
    for name,(p,s) in expected.items():
        c=columns.get(name)
        if not isinstance(c,Numeric) or type(c.precision) is not int or type(c.scale) is not int:raise ValueError("Numeric declaration mismatch: "+name)
        actual=(c.precision,c.scale)
        if minimum:
            matches=c.scale>=s and c.precision-c.scale>=p-s
        else:matches=actual==(p,s)
        if not matches:raise ValueError("Numeric declaration mismatch: "+name)
        result[name]=actual
    return result

def numeric_inventory(db,table,*,schema=None):
    return {c["name"]:(c["type"].precision,c["type"].scale) for c in inspect(db.engine).get_columns(table,schema=schema) if isinstance(c["type"],Numeric)}

def validate_precision(precision,scale):
    if type(precision) is not int or type(scale) is not int or not 1<=precision<=1000 or not 0<=scale<=precision:raise ValueError("Invalid numeric precision")
    return precision,scale

def integer_digits(precision,scale):
    p,s=validate_precision(precision,scale)
    return p-s

def declared_numeric_columns(inventory):
    return tuple(sorted(n for n,(p,s) in inventory.items() if type(p) is int and type(s) is int))

def unspecified_numeric_columns(inventory):
    return tuple(sorted(set(inventory)-set(declared_numeric_columns(inventory))))

def precision_mismatches(inventory,expected):
    return {n:{"expected":validate_precision(*v),"actual":inventory.get(n)} for n,v in expected.items() if inventory.get(n)!=validate_precision(*v)}

def precision_changes(previous,current):
    return {n:{"before":previous.get(n),"after":current.get(n)} for n in sorted(previous.keys()|current.keys()) if previous.get(n)!=current.get(n)}

def narrowed_capacity(previous,current):
    result=[]
    for name in previous.keys()&current.keys():
        if name not in declared_numeric_columns(previous) or name not in declared_numeric_columns(current):continue
        p,s=previous[name];q,t=current[name]
        if t<s or integer_digits(q,t)<integer_digits(p,s):result.append(name)
    return tuple(sorted(result))

def precision_report(db,table,expected,*,schema=None):
    inventory=numeric_inventory(db,table,schema=schema)
    return {"inventory":inventory,"mismatches":precision_mismatches(inventory,expected),"unspecified":unspecified_numeric_columns(inventory)}

def require_precision_report(db,table,expected,*,schema=None):
    report=precision_report(db,table,expected,schema=schema)
    if report["mismatches"]:raise ValueError("Numeric schema mismatch")
    return report

