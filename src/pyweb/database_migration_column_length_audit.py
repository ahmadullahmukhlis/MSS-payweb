from sqlalchemy import inspect
def verify_lengths(db,table,expected,*,schema=None):
    columns={c["name"]:getattr(c["type"],"length",None) for c in inspect(db.engine).get_columns(table,schema=schema)}
    for name,length in expected.items():
        if type(length) is not int or length<1:raise ValueError("Invalid expected length")
        if columns.get(name)!=length:raise ValueError("Column length mismatch: "+name)
    return {n:columns[n] for n in expected}
