from sqlalchemy import inspect,Numeric
def verify_precision(db,table,expected,*,schema=None):
    columns={c["name"]:c["type"] for c in inspect(db.engine).get_columns(table,schema=schema)}
    result={}
    for name,(precision,scale) in expected.items():
        if type(precision) is not int or type(scale) is not int or not 0<=scale<=precision or precision<1:raise ValueError("Invalid precision contract")
        column=columns.get(name)
        if not isinstance(column,Numeric) or (column.precision,column.scale)!=(precision,scale):raise ValueError("Numeric declaration mismatch: "+name)
        result[name]=(precision,scale)
    return result

def validate_precision(precision,scale):
    if type(precision) is not int or type(scale) is not int or precision<1 or not 0<=scale<=precision:
        raise ValueError("Invalid precision")
    return precision,scale

def precision_inventory(db,table,*,schema=None):
    return {c["name"]:(c["type"].precision,c["type"].scale) for c in inspect(db.engine).get_columns(table,schema=schema) if isinstance(c["type"],Numeric) and type(c["type"].precision) is int and type(c["type"].scale) is int}

def validate_contract(expected):
    if not isinstance(expected,dict) or not 1<=len(expected)<=1000 or any(not isinstance(n,str) or not n or not isinstance(v,(tuple,list)) or len(v)!=2 for n,v in expected.items()):
        raise ValueError("Invalid numeric contract")
    return {n:validate_precision(*v) for n,v in expected.items()}

def integer_digits(precision,scale):
    p,s=validate_precision(precision,scale)
    return p-s

def precision_mismatches(actual,expected):
    return {n:{"actual":actual.get(n),"expected":v} for n,v in validate_contract(expected).items() if actual.get(n)!=v}

def scale_reductions(actual,expected):
    return tuple(sorted(n for n,v in validate_contract(expected).items() if n in actual and v[1]<actual[n][1]))

def integer_reductions(actual,expected):
    return tuple(sorted(n for n,v in validate_contract(expected).items() if n in actual and integer_digits(*v)<integer_digits(*actual[n])))

def precision_report(db,table,expected,*,schema=None):
    actual=precision_inventory(db,table,schema=schema)
    return {"table":table,"mismatches":precision_mismatches(actual,expected),"scale_reductions":scale_reductions(actual,expected),"integer_reductions":integer_reductions(actual,expected)}

def require_no_reductions(db,table,expected,*,schema=None):
    report=precision_report(db,table,expected,schema=schema)
    if report["scale_reductions"] or report["integer_reductions"]:
        raise ValueError("Numeric capacity reduction")
    return report

def require_precision_report(db,table,expected,*,schema=None):
    report=precision_report(db,table,expected,schema=schema)
    if report["mismatches"]:
        raise ValueError("Numeric declaration mismatch")
    return report
