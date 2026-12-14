def stream_rows(session,statement,*,batch_size=100,max_rows=10000):
    if type(batch_size) is not int or type(max_rows) is not int or not 1<=batch_size<=1000 or max_rows<1:raise ValueError("Invalid streaming budget")
    result=session.execute(statement.execution_options(yield_per=batch_size))
    try:
        for i,row in enumerate(result):
            if i>=max_rows:raise ValueError("Result row budget exceeded")
            yield row
    finally:result.close()
