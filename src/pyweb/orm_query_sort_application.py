def apply_sort(statement, columns, fields, *, tie_breaker=None):
    fields=tuple(fields)
    if len(fields)>20: raise ValueError("Too many sort fields")
    seen=set()
    expressions=[]
    for name,descending in fields:
        if not isinstance(name,str) or name not in columns or name in seen or type(descending) is not bool:
            raise ValueError("Invalid sort field")
        seen.add(name)
        column=columns[name]
        expressions.append(column.desc() if descending else column.asc())
    if tie_breaker is not None and tie_breaker not in seen:
        if tie_breaker not in columns: raise ValueError("Unknown tie breaker")
        expressions.append(columns[tie_breaker].asc())
    return statement.order_by(None).order_by(*expressions)
