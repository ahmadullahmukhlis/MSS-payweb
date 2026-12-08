from sqlalchemy import inspect

def stream(query,*,batch_size=100):
    if type(batch_size) is not int or not 1<=batch_size<=1000:raise ValueError("Invalid batch size")
    statement=query._select().execution_options(yield_per=batch_size)
    result=query.session.scalars(statement)
    try:
        yield from result
    finally:
        result.close()
