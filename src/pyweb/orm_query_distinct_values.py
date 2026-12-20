def distinct_values(statement, columns, *, maximum=1000):
    columns=tuple(columns)
    if not columns or len(columns)>20 or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid distinct query")
    return statement.with_only_columns(*columns,maintain_column_froms=True).order_by(None).distinct().limit(maximum)
