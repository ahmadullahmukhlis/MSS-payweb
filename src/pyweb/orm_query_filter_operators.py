def apply_filters(statement, columns, filters):
    rows=tuple(filters)
    if len(rows)>50: raise ValueError("Too many filters")
    for field,operator,value in rows:
        if field not in columns: raise ValueError("Unknown field")
        c=columns[field]
        if operator=="eq": expr=c==value
        elif operator=="ne": expr=c!=value
        elif operator=="gt": expr=c>value
        elif operator=="lt": expr=c<value
        elif operator=="in":
            if not isinstance(value,(tuple,list)) or len(value)>1000: raise ValueError("Invalid IN values")
            expr=c.in_(value)
        else: raise ValueError("Unknown operator")
        statement=statement.where(expr)
    return statement
