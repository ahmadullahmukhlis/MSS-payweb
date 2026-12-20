def apply_null_filters(statement,columns,filters):
    from itertools import islice
    filters=tuple(islice(filters,51))
    if len(filters)>50: raise ValueError("Too many filters")
    seen=set()
    for name,is_null in filters:
        if name not in columns or type(is_null) is not bool or name in seen:
            raise ValueError("Invalid null filter")
        seen.add(name)
        column=columns[name]
        statement=statement.where(column.is_(None) if is_null else column.is_not(None))
    return statement
