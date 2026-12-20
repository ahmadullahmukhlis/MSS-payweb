def distinct_values(statement, columns, *, maximum=1000):
    from itertools import islice
    if isinstance(columns,(str,bytes)):raise ValueError('Expected column inventory')
    columns=tuple(islice(columns,21))
    if not columns or len(columns)>20 or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid distinct query")
    existing=statement._limit_clause
    if existing is not None:
        value=getattr(existing,'value',None)
        if type(value) is not int:raise ValueError('Unsupported dynamic limit')
        maximum=min(maximum,value)
    return statement.with_only_columns(*columns,maintain_column_froms=True).order_by(None).distinct().limit(maximum)
