from sqlalchemy import select

def stream_partitions(session, statement, *, size=100, scalars=False):
    if type(size) is not int or not 1<=size<=10000 or type(scalars) is not bool:
        raise ValueError("Invalid stream options")
    result=session.execute(statement.execution_options(yield_per=size))
    try:
        view=result.scalars() if scalars else result
        for partition in view.partitions(size):
            yield tuple(partition)
    finally:
        result.close()

def each_partition(session,statement,callback,*,size=100,scalars=False):
    if not callable(callback):
        raise TypeError("Expected callback")
    count=0
    stream=stream_partitions(session,statement,size=size,scalars=scalars)
    try:
        for partition in stream:
            count+=len(partition)
            if callback(partition) is False:
                break
        return count
    finally:
        stream.close()
