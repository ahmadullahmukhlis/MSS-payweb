from sqlalchemy import func,select
def aggregate_columns(statement, fields):
    source=statement.subquery()
    if not fields or len(fields)>50: raise ValueError("Invalid aggregate fields")
    expressions=[]
    for alias,(field,operation) in fields.items():
        if not isinstance(alias,str) or not alias.isidentifier() or field not in source.c or operation not in ("sum","avg","min","max","count"):
            raise ValueError("Invalid aggregate")
        expressions.append(getattr(func,operation)(source.c[field]).label(alias))
    return select(*expressions)
