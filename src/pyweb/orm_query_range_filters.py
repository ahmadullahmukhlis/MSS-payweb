def apply_ranges(statement,columns,ranges):
    rows=tuple(ranges)
    if len(rows)>50: raise ValueError("Too many ranges")
    for field,lower,upper in rows:
        if field not in columns or (lower is None and upper is None): raise ValueError("Invalid range")
        if lower is not None and upper is not None and lower>upper: raise ValueError("Reversed range")
        if lower is not None: statement=statement.where(columns[field]>=lower)
        if upper is not None: statement=statement.where(columns[field]<=upper)
    return statement
