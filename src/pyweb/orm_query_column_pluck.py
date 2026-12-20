def pluck(session, statement, value_column, *, key_column=None, maximum=10000):
    if type(maximum) is not int or not 1<=maximum<=100000:
        raise ValueError("Invalid maximum")
    columns=(value_column,) if key_column is None else (key_column,value_column)
    query=statement.with_only_columns(*columns,maintain_column_froms=True)
    result=session.execute(query)
    try:
        rows=result.fetchmany(maximum+1)
        if len(rows)>maximum: raise ValueError("Result limit exceeded")
        if key_column is None: return [row[0] for row in rows]
        output={}
        for key,value in rows:
            if key in output: raise ValueError("Duplicate key")
            output[key]=value
        return output
    finally:
        result.close()
