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

def precision_inventory(db,table,*,schema=None):
    return {c["name"]:(c["type"].precision,c["type"].scale) for c in inspect(db.engine).get_columns(table,schema=schema) if isinstance(c["type"],Numeric) and type(c["type"].precision) is int and type(c["type"].scale) is int}

def validate_contract(expected):
    if not isinstance(expected,dict) or not 1<=len(expected)<=1000 or any(not isinstance(n,str) or not n or not isinstance(v,(tuple,list)) or len(v)!=2 for n,v in expected.items()):
        raise ValueError("Invalid numeric contract")
    return {n:validate_precision(*v) for n,v in expected.items()}

def scale_reductions(actual,expected):
    return tuple(sorted(n for n,v in validate_contract(expected).items() if n in actual and v[1]<actual[n][1]))

def integer_reductions(actual,expected):
    return tuple(sorted(n for n,v in validate_contract(expected).items() if n in actual and integer_digits(*v)<integer_digits(*actual[n])))

def precision_risk_report(db,table,expected,*,schema=None):
    actual=precision_inventory(db,table,schema=schema)
    expected=validate_contract(expected)
    return {"table":table,"mismatches":precision_mismatches(actual,expected),"scale_reductions":scale_reductions(actual,expected),"integer_reductions":integer_reductions(actual,expected)}

def require_no_reductions(db,table,expected,*,schema=None):
    report=precision_risk_report(db,table,expected,schema=schema)
    if report["scale_reductions"] or report["integer_reductions"]:
        raise ValueError("Numeric capacity reduction")
    return report

def require_precision_risk_report(db,table,expected,*,schema=None):
    report=precision_risk_report(db,table,expected,schema=schema)
    if report["mismatches"]:
        raise ValueError("Numeric declaration mismatch")
    return report

from decimal import Decimal

def precision_maximum(precision,scale):
    p,s=validate_precision(precision,scale)
    return Decimal((0,(9,)*p,-s))

def precision_quantum(precision,scale):
    _,s=validate_precision(precision,scale)
    return Decimal((0,(1,),-s))

def precision_accepts(value,precision,scale):
    from decimal import InvalidOperation
    p,s=validate_precision(precision,scale)
    if isinstance(value,bool) or not isinstance(value,(int,str,Decimal)): return False
    try: d=Decimal(value)
    except InvalidOperation: return False
    if not d.is_finite(): return False
    if not d: return True
    parts=d.as_tuple();digits=list(parts.digits);exponent=parts.exponent
    while digits and digits[-1]==0: digits.pop();exponent+=1
    return exponent>=-s and len(digits)+exponent<=p-s

def precision_integer_inventory(inventory):
    return {k:integer_digits(*v) for k,v in validate_contract(inventory).items()}

def precision_scale_inventory(inventory):
    return {k:v[1] for k,v in validate_contract(inventory).items()}

def precision_can_widen(before,after):
    p,s=validate_precision(*before);q,t=validate_precision(*after)
    return t>=s and q-t>=p-s

def precision_widening_plan(before,after):
    a,b=map(validate_contract,(before,after))
    return {k:b[k] for k in a.keys()&b.keys() if a[k]!=b[k] and precision_can_widen(a[k],b[k])}

def precision_capacity_report(before,after):
    a,b=map(validate_contract,(before,after))
    return {'removed':tuple(sorted(a.keys()-b.keys())),'added':tuple(sorted(b.keys()-a.keys())),'narrowed':tuple(sorted(k for k in a.keys()&b.keys() if not precision_can_widen(a[k],b[k])))}

def precision_require_safe_change(before,after):
    report=precision_capacity_report(before,after)
    if report['removed'] or report['narrowed']: raise ValueError('Numeric capacity loss')
    return report

def precision_value_report(values,contract):
    contract=validate_contract(contract)
    if not isinstance(values,Mapping) or not values.keys()<=contract.keys(): raise ValueError('Invalid values')
    return {k:precision_accepts(v,*contract[k]) for k,v in values.items()}
