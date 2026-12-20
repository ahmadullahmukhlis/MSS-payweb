from sqlalchemy import select,func

def group_counts(statement, fields):
    fields=tuple(fields)
    source=statement.subquery()
    if not fields or len(fields)>20 or len(set(fields))!=len(fields) or any(f not in source.c or f=="row_count" for f in fields):
        raise ValueError("Invalid grouping fields")
    cols=[source.c[f] for f in fields]
    return select(*cols,func.count().label("row_count")).group_by(*cols)
