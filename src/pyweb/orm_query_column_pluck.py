def pluck(session, statement, value_column, *, key_column=None, maximum=10000, duplicates='error'):
    if duplicates not in ('error','first','last'):raise ValueError('Invalid duplicate policy')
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
            if key in output:
                if duplicates=="error":raise ValueError("Duplicate key")
                if duplicates=="first":continue
            output[key]=value
        return output
    finally:
        result.close()
