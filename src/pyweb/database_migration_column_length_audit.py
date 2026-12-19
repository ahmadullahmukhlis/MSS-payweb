from sqlalchemy import inspect
def verify_lengths(db,table,expected,*,schema=None):
    columns={c["name"]:getattr(c["type"],"length",None) for c in inspect(db.engine).get_columns(table,schema=schema)}
    for name,length in expected.items():
        if type(length) is not int or length<1:raise ValueError("Invalid expected length")
        if columns.get(name)!=length:raise ValueError("Column length mismatch: "+name)
    return {n:columns[n] for n in expected}

def length_inventory(db,table,*,schema=None):
    return {c["name"]:getattr(c["type"],"length",None) for c in inspect(db.engine).get_columns(table,schema=schema)}

def validate_lengths(expected):
    if not isinstance(expected,dict) or not 1<=len(expected)<=1000 or any(not isinstance(n,str) or not n or type(v) is not int or v<1 for n,v in expected.items()):
        raise ValueError("Invalid length contract")
    return dict(expected)

def length_mismatches(actual,expected):
    return {n:{"actual":actual.get(n),"expected":v,"missing":n not in actual} for n,v in validate_lengths(expected).items() if actual.get(n)!=v}

def bounded_columns(actual):
    return {n:v for n,v in actual.items() if type(v) is int and v>0}

def unbounded_columns(actual):
    return tuple(sorted(n for n,v in actual.items() if v is None))

def narrowing_columns(actual,expected):
    return tuple(sorted(n for n,v in validate_lengths(expected).items() if type(actual.get(n)) is int and v<actual[n]))

def widening_columns(actual,expected):
    return tuple(sorted(n for n,v in validate_lengths(expected).items() if type(actual.get(n)) is int and v>actual[n]))

def length_report(db,table,expected,*,schema=None):
    actual=length_inventory(db,table,schema=schema)
    return {"table":table,"mismatches":length_mismatches(actual,expected),"narrowing":narrowing_columns(actual,expected),"widening":widening_columns(actual,expected)}

def require_no_narrowing(db,table,expected,*,schema=None):
    report=length_report(db,table,expected,schema=schema)
    if report["narrowing"]:
        raise ValueError("Column narrowing detected")
    return report

def require_length_report(db,table,expected,*,schema=None):
    report=length_report(db,table,expected,schema=schema)
    if report["mismatches"]:
        raise ValueError("Length mismatch")
    return report
