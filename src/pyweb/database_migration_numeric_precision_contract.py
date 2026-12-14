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
