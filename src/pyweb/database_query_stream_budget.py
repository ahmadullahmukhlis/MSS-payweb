def stream_rows(session,statement,*,batch_size=100,max_rows=10000,cancelled=None):
    if type(batch_size) is not int or type(max_rows) is not int or not 1<=batch_size<=1000 or not 1<=max_rows<=10_000_000:raise ValueError("Invalid streaming budget")
    if cancelled is not None and not callable(cancelled):raise TypeError("Cancellation callback required")
    def check():
        if cancelled is None:return False
        result=cancelled()
        if type(result) is not bool:raise TypeError("Cancellation callback must return boolean")
        return result
    if check():return
    result=session.execute(statement.execution_options(yield_per=batch_size))
    try:
        for i,row in enumerate(result):
            if check():return
            if i>=max_rows:raise ValueError("Result row budget exceeded")
            yield row
    finally:result.close()
