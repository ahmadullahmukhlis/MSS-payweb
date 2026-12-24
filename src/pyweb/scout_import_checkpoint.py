"""Advance import cursors only after the search provider confirms a batch."""
from .scout_import import ModelImport,wait_task

def import_checkpoint(importer,principal,*,after=0,limit=100,wait=wait_task,require_ack=False):
    if not isinstance(importer,ModelImport) or not callable(wait):
        raise TypeError("ModelImport and task waiter required")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500 or type(require_ack) is not bool:
        raise ValueError("Invalid checkpoint options")
    result=importer.batch(principal,after=after,limit=limit)
    if not isinstance(result,dict) or not {"task","count","next_after"}<=result.keys():
        raise ValueError("Invalid import result")
    task,count,cursor=result["task"],result["count"],result["next_after"]
    if type(count) is not int or not 0<=count<=limit:
        raise ValueError("Invalid import count")
    if count==0:
        if task is not None or cursor is not None:raise ValueError("Invalid empty batch")
    elif type(task) is not int or not 0<=task<2**63:
        raise ValueError("Invalid import task")
    if cursor is not None and (type(cursor) is not int or not after<cursor<2**63 or count!=limit):
        raise ValueError("Invalid checkpoint cursor")
    if task is not None:
        from .orm_tools import sync_call
        ack=sync_call(wait,importer.engine,task)
        if ack is False or (require_ack and ack is not True):
            raise RuntimeError("Import acknowledgement missing")
    return {"indexed":count,"next_after":cursor,"finished":cursor is None,"task":task}

def validate_checkpoint(document):
    if not isinstance(document,dict) or set(document)!={'indexed','next_after','finished','task'}:raise ValueError('Invalid checkpoint')
    n,c,f,t=(document[k] for k in ('indexed','next_after','finished','task'))
    if type(n) is not int or not 0<=n<=500 or type(f) is not bool or f!=(c is None) or c is not None and (type(c) is not int or not 0<c<2**63) or (n==0 and (c is not None or t is not None)) or (n>0 and (type(t) is not int or not 0<=t<2**63)):raise ValueError('Invalid checkpoint')
    return dict(document)

def checkpoint_cursor(document):
    return validate_checkpoint(document)['next_after']

def checkpoint_finished(document):
    return validate_checkpoint(document)['finished']

def checkpoint_digest(document):
    import hashlib,json
    return hashlib.sha256(json.dumps(validate_checkpoint(document),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def checkpoint_verify(document,expected):
    import hmac
    return isinstance(expected,str) and expected.isascii() and hmac.compare_digest(checkpoint_digest(document),expected)

def checkpoint_progress(documents):
    from itertools import islice
    rows=tuple(validate_checkpoint(row) for row in islice(documents,1001))
    if len(rows)>1000:raise ValueError('Checkpoint budget exceeded')
    for previous,current in zip(rows,rows[1:]):
        if previous['finished'] or current['next_after'] is not None and current['next_after']<=previous['next_after']:raise ValueError('Invalid cursor progression')
    return {'indexed':sum(r['indexed'] for r in rows),'batches':len(rows),'finished':bool(rows) and rows[-1]['finished'],'next_after':rows[-1]['next_after'] if rows else None}

def checkpoint_resume(importer,principal,document,*,limit=100,wait=wait_task):
    row=validate_checkpoint(document)
    if row['finished']:raise ValueError('Import already finished')
    return import_checkpoint(importer,principal,after=row['next_after'],limit=limit,wait=wait,require_ack=True)

def import_batches(importer,principal,*,after=0,limit=100,max_batches=10,wait=wait_task):
    if type(max_batches) is not int or not 1<=max_batches<=1000:raise ValueError('Invalid batch budget')
    for _ in range(max_batches):
        row=import_checkpoint(importer,principal,after=after,limit=limit,wait=wait,require_ack=True)
        yield row
        if row['finished']:return
        after=row['next_after']

def import_report(importer,principal,**options):
    return checkpoint_progress(import_batches(importer,principal,**options))

def require_finished(documents):
    report=checkpoint_progress(documents)
    if not report['finished']:raise RuntimeError('Import incomplete')
    return report
