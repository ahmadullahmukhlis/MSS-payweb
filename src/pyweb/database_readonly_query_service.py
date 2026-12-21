from sqlalchemy import text

def read_report(db,statement,parameters=None,*,limit=1000):
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select):raise TypeError("Expected SQLAlchemy SELECT")
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid row limit")
    with db.transaction() as session:
        if db.engine.dialect.name=="postgresql":session.execute(text("SET TRANSACTION READ ONLY"))
        rows=session.execute(statement.limit(limit+1),parameters or {}).mappings().all()
        if len(rows)>limit:raise ValueError("Report exceeds row limit")
        return [dict(row) for row in rows]

def report_statement(statement,*,limit=1000):
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select): raise TypeError("Expected SQLAlchemy SELECT")
    if type(limit) is not int or not 1<=limit<=10000: raise ValueError("Invalid row limit")
    clause=statement._limit_clause
    if clause is None: return statement.limit(limit+1)
    value=getattr(clause,"value",None)
    if type(value) is not int or value<0: raise ValueError("Expected literal limit")
    return statement.limit(min(value,limit+1))

def read_bounded_report(db,statement,parameters=None,*,limit=1000):
    prepared=report_statement(statement,limit=limit)
    if parameters is not None and not isinstance(parameters,dict): raise TypeError("Expected parameters")
    with db.transaction() as session:
        if db.engine.dialect.name=="postgresql": session.execute(text("SET TRANSACTION READ ONLY"))
        rows=session.execute(prepared,parameters or {}).mappings().all()
        if len(rows)>limit: raise ValueError("Report exceeds row limit")
        return [dict(row) for row in rows]

def read_report_first(db,statement,parameters=None):
    prepared=report_statement(statement,limit=1)
    if prepared._limit_clause.value==0: return None
    rows=read_bounded_report(db,prepared.limit(1),parameters,limit=1)
    return rows[0] if rows else None

def read_report_sole(db,statement,parameters=None):
    rows=read_bounded_report(db,statement,parameters,limit=1)
    if not rows: raise LookupError("Report row missing")
    return rows[0]

def read_report_columns(db,statement,columns,parameters=None,*,limit=1000):
    if not isinstance(columns,(list,tuple)) or not columns or len(columns)>128 or any(not isinstance(v,str) or not v for v in columns) or len(set(columns))!=len(columns): raise ValueError("Invalid columns")
    report_statement(statement,limit=limit)
    if any(k not in statement.selected_columns.keys() for k in columns): raise ValueError("Missing report columns")
    rows=read_bounded_report(db,statement,parameters,limit=limit)
    return [{k:r[k] for k in columns} for r in rows]

def read_report_scalar(db,statement,parameters=None):
    row=read_report_sole(db,statement,parameters)
    if len(row)!=1: raise ValueError("Expected scalar column")
    return next(iter(row.values()))

def read_report_exists(db,statement,parameters=None):
    return read_report_first(db,statement,parameters) is not None

def read_report_map(db,statement,key,value,parameters=None,*,limit=1000):
    rows=read_report_columns(db,statement,[key,value],parameters,limit=limit)
    result={}
    for row in rows:
        if row[key] in result: raise ValueError("Duplicate report key")
        result[row[key]]=row[value]
    return result

def read_report_transform(db,statement,transform,parameters=None,*,limit=1000):
    from .orm_tools import sync_call
    if not callable(transform): raise TypeError("Expected transform")
    return [sync_call(transform,row) for row in read_bounded_report(db,statement,parameters,limit=limit)]

def read_report_summary(db,statement,parameters=None,*,limit=1000):
    rows=read_bounded_report(db,statement,parameters,limit=limit)
    return {"count":len(rows),"columns":tuple(statement.selected_columns.keys()),"rows":rows}
