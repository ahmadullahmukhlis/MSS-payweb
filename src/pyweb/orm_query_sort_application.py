def apply_sort(statement, columns, fields, *, tie_breaker=None, nulls=None):
    from itertools import islice
    if nulls not in (None,'first','last'):raise ValueError('Invalid null ordering')
    fields=tuple(islice(fields,21))
    if len(fields)>20: raise ValueError("Too many sort fields")
    seen=set()
    expressions=[]
    for name,descending in fields:
        if not isinstance(name,str) or name not in columns or name in seen or type(descending) is not bool:
            raise ValueError("Invalid sort field")
        seen.add(name)
        column=columns[name]
        expression=column.desc() if descending else column.asc()
        if nulls=='first':expression=expression.nulls_first()
        elif nulls=='last':expression=expression.nulls_last()
        expressions.append(expression)
    if tie_breaker is not None and tie_breaker not in seen:
        if tie_breaker not in columns: raise ValueError("Unknown tie breaker")
        expressions.append(columns[tie_breaker].asc())
    return statement.order_by(None).order_by(*expressions)
