def apply_filters(statement, columns, filters):
    from itertools import islice
    rows=tuple(islice(filters,51))
    if len(rows)>50: raise ValueError("Too many filters")
    for field,operator,value in rows:
        if field not in columns: raise ValueError("Unknown field")
        c=columns[field]
        if operator=="eq": expr=c==value
        elif operator=="ne": expr=c!=value
        elif operator=="gt": expr=c>value
        elif operator=="lt": expr=c<value
        elif operator=="gte": expr=c>=value
        elif operator=="lte": expr=c<=value
        elif operator=="is_null":
            if type(value) is not bool:raise ValueError("Expected boolean null filter")
            expr=c.is_(None) if value else c.is_not(None)
        elif operator=="not_in":
            if not isinstance(value,(tuple,list)) or len(value)>1000 or any(item is None for item in value):raise ValueError("Invalid NOT IN values")
            expr=c.not_in(value)
        elif operator=="in":
            if not isinstance(value,(tuple,list)) or len(value)>1000: raise ValueError("Invalid IN values")
            expr=c.in_(value)
        else: raise ValueError("Unknown operator")
        statement=statement.where(expr)
    return statement
