def stream(query,*,batch_size=100,max_rows=None,cancelled=None):
    if type(batch_size) is not int or not 1<=batch_size<=1000 or (max_rows is not None and (type(max_rows) is not int or not 1<=max_rows<=1000000)) or (cancelled is not None and not callable(cancelled)):raise ValueError("Invalid streaming policy")
    if cancelled is not None and cancelled():return
    statement=query._select().execution_options(yield_per=batch_size)
    result=query.session.scalars(statement)
    try:
        for index,row in enumerate(result):
            if cancelled is not None and cancelled():return
            if max_rows is not None and index>=max_rows:return
            yield row
            if max_rows is not None and index+1>=max_rows:return
    finally:result.close()
