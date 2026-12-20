from sqlalchemy import inspect
from collections.abc import Mapping

def verify_lengths(db,table,expected,*,schema=None,minimum=False):
    if not isinstance(table,str) or not 1<=len(table)<=256 or not isinstance(expected,Mapping) or len(expected)>1000 or type(minimum) is not bool or any(not isinstance(n,str) or not n or type(v) is not int or not 1<=v<2**63 for n,v in expected.items()):raise ValueError("Invalid expected length")
    columns={c["name"]:getattr(c["type"],"length",None) for c in inspect(db.engine).get_columns(table,schema=schema)}
    for name,length in expected.items():
        actual=columns.get(name)
        if type(actual) is not int or (actual<length if minimum else actual!=length):raise ValueError("Column length mismatch: "+name)
    return {n:columns[n] for n in expected}

def length_inventory(db,table,*,schema=None):
    return {c["name"]:getattr(c["type"],"length",None) for c in inspect(db.engine).get_columns(table,schema=schema)}

def declared_lengths(inventory):
    return {n:v for n,v in inventory.items() if type(v) is int and v>0}

def unspecified_lengths(inventory):
    return tuple(sorted(set(inventory)-set(declared_lengths(inventory))))

def length_mismatches(inventory,expected):
    if not isinstance(expected,dict) or any(type(v) is not int or v<1 for v in expected.values()):raise ValueError("Invalid length contract")
    return {n:{"expected":v,"actual":inventory.get(n)} for n,v in expected.items() if inventory.get(n)!=v}

def length_changes(previous,current):
    return {n:{"before":previous.get(n),"after":current.get(n)} for n in sorted(previous.keys()|current.keys()) if previous.get(n)!=current.get(n) or (n in previous)!=(n in current)}

def shortened_columns(previous,current):
    a=declared_lengths(previous);b=declared_lengths(current)
    return tuple(sorted(n for n in a.keys()&b.keys() if b[n]<a[n]))

def newly_bounded_columns(previous,current):
    return tuple(sorted(n for n in unspecified_lengths(previous) if n in declared_lengths(current)))

def validate_text_lengths(values,limits):
    lengths=declared_lengths(limits)
    if not isinstance(values,dict):raise ValueError("Expected mapping")
    return {n:{"length":len(v),"maximum":lengths[n]} for n,v in values.items() if n in lengths and isinstance(v,str) and len(v)>lengths[n]}

def length_report(db,table,expected,*,schema=None):
    inventory=length_inventory(db,table,schema=schema)
    return {"inventory":inventory,"mismatches":length_mismatches(inventory,expected),"unspecified":unspecified_lengths(inventory)}

def require_length_report(db,table,expected,*,schema=None):
    report=length_report(db,table,expected,schema=schema)
    if report["mismatches"]:raise ValueError("Column length mismatch")
    return report

def validate_lengths(expected):
    if not isinstance(expected,dict) or not 1<=len(expected)<=1000 or any(not isinstance(n,str) or not n or type(v) is not int or not 1<=v<2**63 for n,v in expected.items()):
        raise ValueError("Invalid length contract")
    return dict(expected)

def length_risk_mismatches(actual,expected):
    return {n:{"actual":actual.get(n),"expected":v,"missing":n not in actual} for n,v in validate_lengths(expected).items() if actual.get(n)!=v}

def bounded_columns(actual):
    return {n:v for n,v in actual.items() if type(v) is int and v>0}

def unbounded_columns(actual):
    return tuple(sorted(n for n,v in actual.items() if v is None))

def narrowing_columns(actual,expected):
    return tuple(sorted(n for n,v in validate_lengths(expected).items() if type(actual.get(n)) is int and v<actual[n]))

def widening_columns(actual,expected):
    return tuple(sorted(n for n,v in validate_lengths(expected).items() if type(actual.get(n)) is int and v>actual[n]))

def length_risk_report(db,table,expected,*,schema=None):
    actual=length_inventory(db,table,schema=schema)
    return {"table":table,"mismatches":length_risk_mismatches(actual,expected),"narrowing":narrowing_columns(actual,expected),"widening":widening_columns(actual,expected)}

def require_no_narrowing(db,table,expected,*,schema=None):
    report=length_risk_report(db,table,expected,schema=schema)
    if report["narrowing"]:
        raise ValueError("Column narrowing detected")
    return report

def require_length_risk_report(db,table,expected,*,schema=None):
    report=length_risk_report(db,table,expected,schema=schema)
    if report["mismatches"]:
        raise ValueError("Length mismatch")
    return report
