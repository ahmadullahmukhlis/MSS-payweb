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


def stream_partitions(session,statement,*,batch_size=100,max_rows=10000,cancelled=None):
    """Yield independent tuples of rows, closing the underlying iterator on early exit."""
    rows=stream_rows(session,statement,batch_size=batch_size,max_rows=max_rows,cancelled=cancelled)
    try:
        batch=[]
        for row in rows:
            batch.append(row)
            if len(batch)==batch_size:
                yield tuple(batch)
                batch=[]
        if batch:yield tuple(batch)
    finally:rows.close()

def stream_mappings(session,statement,**options):
    rows=stream_rows(session,statement,**options)
    try:
        for row in rows: yield dict(row._mapping)
    finally: rows.close()

def stream_scalars(session,statement,**options):
    rows=stream_rows(session,statement,**options)
    try:
        for row in rows: yield row[0]
    finally: rows.close()

def stream_ndjson(session,statement,**options):
    import json
    rows=stream_mappings(session,statement,**options)
    try:
        for row in rows: yield json.dumps(row,allow_nan=False,separators=(',',':'))+'\n'
    finally: rows.close()

def stream_count(session,statement,**options):
    rows=stream_rows(session,statement,**options)
    try: return sum(1 for _ in rows)
    finally: rows.close()

def stream_first(session,statement,default=None,**options):
    rows=stream_rows(session,statement,**options)
    try: return next(rows,default)
    finally: rows.close()

def stream_map(session,statement,transform,**options):
    if not callable(transform): raise TypeError('Expected callable')
    rows=stream_rows(session,statement,**options)
    try:
        for row in rows: yield transform(row)
    finally: rows.close()

def stream_filter(session,statement,predicate,**options):
    if not callable(predicate): raise TypeError('Expected callable')
    rows=stream_rows(session,statement,**options)
    try:
        for row in rows:
            if predicate(row): yield row
    finally: rows.close()

def stream_reduce(session,statement,reducer,initial,**options):
    if not callable(reducer): raise TypeError('Expected callable')
    rows=stream_rows(session,statement,**options)
    try:
        for row in rows: initial=reducer(initial,row)
        return initial
    finally: rows.close()

def stream_each(session,statement,callback,**options):
    if not callable(callback): raise TypeError('Expected callable')
    rows=stream_rows(session,statement,**options)
    count=0
    try:
        for row in rows: callback(row);count+=1
        return count
    finally: rows.close()

def stream_csv(session,statement,**options):
    import csv,io
    rows=stream_rows(session,statement,**options)
    try:
        for row in rows:
            output=io.StringIO(newline='')
            csv.writer(output,lineterminator='\n').writerow(row)
            yield output.getvalue()
    finally: rows.close()
