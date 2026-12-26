"""Process bounded pages and persist a caller-managed watermark after each success."""
from dataclasses import dataclass
from sqlalchemy import inspect
from .orm_keyset_batches import batches

@dataclass(frozen=True)
class CheckpointResult:
    processed: int
    pages: int
    last_key: object

def run_checkpointed(model,session,handler,checkpoint,*,after=None,size=100,max_pages=10,predicates=()):
    if not callable(handler) or not callable(checkpoint) or type(size) is not int or not 1<=size<=1000 or type(max_pages) is not int or not 1<=max_pages<=1000:
        raise ValueError("Invalid checkpoint runner")
    mapper=inspect(model)
    if len(mapper.primary_key)!=1:
        raise ValueError("Single primary key required")
    attr=mapper.get_property_by_column(mapper.primary_key[0]).key
    processed=pages=0
    last=after
    source=batches(model,session,size=size,after=after,predicates=predicates)
    for _ in range(max_pages):
        try: rows=next(source)
        except StopIteration: break
        key=getattr(rows[-1],attr)
        handler(tuple(rows))
        checkpoint(key)
        last=key
        processed+=len(rows)
        pages+=1
    return CheckpointResult(processed,pages,last)


def checkpoint_bounds(size,max_pages):
    if type(size) is not int or not 1<=size<=1000 or type(max_pages) is not int or not 1<=max_pages<=1000: raise ValueError('Invalid checkpoint bounds')
    return size,max_pages


def checkpoint_capacity(size,max_pages):
    a,b=checkpoint_bounds(size,max_pages)
    return a*b


def checkpoint_result_document(result):
    if not isinstance(result,CheckpointResult) or type(result.processed) is not int or result.processed<0 or type(result.pages) is not int or result.pages<0: raise ValueError('Invalid result')
    return {'processed':result.processed,'pages':result.pages,'last_key':result.last_key}


def checkpoint_result_merge(previous,current):
    a,b=map(checkpoint_result_document,(previous,current))
    return CheckpointResult(a['processed']+b['processed'],a['pages']+b['pages'],b['last_key'] if b['pages'] else a['last_key'])


def checkpoint_result_budget(result,*,size,max_pages):
    a,b=checkpoint_bounds(size,max_pages);row=checkpoint_result_document(result)
    return {'within_budget':row['pages']<=b and row['processed']<=a*row['pages'],'page_limit_reached':row['pages']==b}


def checkpoint_run_checked(model,session,handler,checkpoint,**options):
    from .orm_tools import sync_call
    if not callable(handler) or not callable(checkpoint): raise TypeError('Expected callbacks')
    return run_checkpointed(model,session,lambda rows:sync_call(handler,rows),lambda key:sync_call(checkpoint,key),**options)


def checkpoint_resume(model,session,handler,load,save,**options):
    from .orm_tools import sync_call
    if not callable(load) or not callable(save) or 'after' in options: raise ValueError('Invalid resume policy')
    return checkpoint_run_checked(model,session,handler,save,after=sync_call(load),**options)


def checkpoint_after_result(result,model,session,handler,save,**options):
    if 'after' in options: raise ValueError('Checkpoint already supplied')
    row=checkpoint_result_document(result)
    return checkpoint_result_merge(result,checkpoint_run_checked(model,session,handler,save,after=row['last_key'],**options))


def checkpoint_handler_map(callback,consume):
    from .orm_tools import sync_call
    if not callable(callback) or not callable(consume): raise TypeError('Expected callbacks')
    return lambda rows:sync_call(consume,tuple(sync_call(callback,row) for row in rows))


def checkpoint_require_progress(result):
    row=checkpoint_result_document(result)
    if not row['processed'] or not row['pages']: raise RuntimeError('No checkpoint progress')
    return result

def checkpoint_transaction_policy(*,size=100,max_pages=10):
    checkpoint_bounds(size,max_pages)
    return {"size":size,"max_pages":max_pages}

def checkpoint_primary_key(model):
    mapper=inspect(model)
    if len(mapper.primary_key)!=1:raise ValueError("Single primary key required")
    return mapper.get_property_by_column(mapper.primary_key[0]).key

def checkpoint_page(model,session,after,*,size=100,predicates=()):
    checkpoint_bounds(size,1)
    source=batches(model,session,size=size,after=after,predicates=predicates)
    try:return tuple(next(source,()))
    finally:
        close=getattr(source,"close",None)
        if callable(close):close()

_CHECKPOINT_AFTER_UNSET = object()

def checkpoint_page_key(model,rows,after=_CHECKPOINT_AFTER_UNSET):
    attr=checkpoint_primary_key(model)
    if after is _CHECKPOINT_AFTER_UNSET:
        if not rows:raise ValueError("Invalid page")
        after=None
    if not rows:return after
    keys=tuple(getattr(row,attr) for row in rows)
    if any(v is None for v in keys) or any(a>=b for a,b in zip(keys,keys[1:])) or after is not None and keys[0]<=after:raise ValueError("Nonadvancing checkpoint")
    return keys[-1]

def checkpoint_transaction_page(db,model,handler,load,save,*,size=100,predicates=()):
    from .orm_tools import sync_call
    if not all(callable(v) for v in (handler,load,save)):raise TypeError("Expected transactional callbacks")
    with db.transaction() as session:
        after=sync_call(load,session)
        rows=checkpoint_page(model,session,after,size=size,predicates=predicates)
        if not rows:return CheckpointResult(0,0,after)
        key=checkpoint_page_key(model,rows,after)
        sync_call(handler,session,rows)
        if sync_call(save,session,after,key) is not True:raise RuntimeError("Checkpoint conflict")
        return CheckpointResult(len(rows),1,key)

def checkpoint_transaction_run(db,model,handler,load,save,*,size=100,max_pages=10,predicates=()):
    checkpoint_transaction_policy(size=size,max_pages=max_pages)
    result=CheckpointResult(0,0,None)
    for _ in range(max_pages):
        page=checkpoint_transaction_page(db,model,handler,load,save,size=size,predicates=predicates)
        if not page.pages:
            return result if result.pages else page
        if result.pages and page.last_key<=result.last_key:raise RuntimeError("Checkpoint moved backward")
        result=checkpoint_result_merge(result,page)
        if page.processed<size:break
    return result

def checkpoint_transaction_authorized(db,model,handler,load,save,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,model) is not True:raise PermissionError("Checkpoint processing denied")
    return checkpoint_transaction_run(db,model,handler,load,save,**options)

def checkpoint_page_handler(transform,consume):
    from .orm_tools import sync_call
    if not callable(transform) or not callable(consume):raise TypeError("Expected callbacks")
    return lambda session,rows:sync_call(consume,session,tuple(sync_call(transform,row) for row in rows))

def checkpoint_report(result,*,size,max_pages):
    return {**checkpoint_result_document(result),**checkpoint_result_budget(result,size=size,max_pages=max_pages),"remaining_capacity":checkpoint_capacity(size,max_pages)-result.processed}

def checkpoint_transaction_service(db,model,handler,load,save,*,size=100,max_pages=10):
    policy=checkpoint_transaction_policy(size=size,max_pages=max_pages)
    return lambda:checkpoint_transaction_run(db,model,handler,load,save,**policy)

def checkpoint_page_validate(model,rows,after,*,size):
    checkpoint_bounds(size,1)
    if not isinstance(rows,(list,tuple)) or not 1<=len(rows)<=size:raise ValueError("Invalid page")
    keys=[checkpoint_page_key(model,[r]) for r in rows]
    if any(a>=b for a,b in zip(keys,keys[1:])) or after is not None and keys[0]<=after:raise ValueError("Nonmonotonic page")
    return keys[-1]

def checkpoint_page_consume(session,model,rows,after,handler,save,*,size=100):
    from .orm_tools import sync_call
    last=checkpoint_page_validate(model,rows,after,size=size)
    with session.begin_nested():
        sync_call(handler,session,tuple(rows))
        if sync_call(save,session,after,last) is not True:raise RuntimeError("Checkpoint conflict")
    return CheckpointResult(len(rows),1,last)

def checkpoint_page_run(model,session,handler,save,*,after=None,size=100,max_pages=10,predicates=()):
    checkpoint_bounds(size,max_pages);result=CheckpointResult(0,0,after)
    from itertools import islice
    for rows in islice(batches(model,session,size=size,after=after,predicates=predicates),max_pages):
        result=checkpoint_result_merge(result,checkpoint_page_consume(session,model,rows,result.last_key,handler,save,size=size))
    return result

def checkpoint_page_transaction(db,model,handler,save,**options):
    with db.transaction() as session:return checkpoint_page_run(model,session,handler,save,**options)

def checkpoint_page_resume(db,model,handler,save,load,**options):
    from .orm_tools import sync_call
    if "after" in options:raise ValueError("Watermark already supplied")
    with db.transaction() as session:return checkpoint_page_run(model,session,handler,save,after=sync_call(load,session),**options)

def checkpoint_page_authorized(db,model,handler,save,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,model) is not True:raise PermissionError("Checkpoint denied")
    return checkpoint_page_transaction(db,model,handler,save,**options)

def checkpoint_page_progress(previous,current):
    a,b=map(checkpoint_result_document,(previous,current))
    if b["pages"]<a["pages"] or b["processed"]<a["processed"]:raise ValueError("Progress regressed")
    return {"processed":b["processed"]-a["processed"],"pages":b["pages"]-a["pages"]}

def checkpoint_page_service(db,model,handler,save):
    if not callable(handler) or not callable(save):raise TypeError("Expected callbacks")
    return lambda **options:checkpoint_page_transaction(db,model,handler,save,**options)

def checkpoint_page_complete(result,*,size,max_pages):
    report=checkpoint_result_budget(result,size=size,max_pages=max_pages)
    if not report["within_budget"]:raise ValueError("Invalid progress")
    return not report["page_limit_reached"]


async def checkpoint_async_page(session,model,handler,load,save,*,size=100,predicates=()):
    """Process and checkpoint a page inside the caller's active AsyncSession transaction."""
    from sqlalchemy.ext.asyncio import AsyncSession
    from .orm_async_query import AsyncQuery
    from .database_async_session import async_savepoint_scope
    from itertools import islice
    from inspect import isawaitable
    if not isinstance(session,AsyncSession) or not session.in_transaction():
        raise RuntimeError("Active AsyncSession transaction required")
    checkpoint_bounds(size,1)
    if not all(callable(fn) for fn in (handler,load,save)):
        raise TypeError("Expected callbacks")
    async def invoke(fn,*args):
        value=fn(*args)
        return await value if isawaitable(value) else value
    if isinstance(predicates,(str,bytes)):raise ValueError("Invalid predicates")
    predicates=tuple(islice(predicates,101))
    if len(predicates)>100:raise ValueError("Too many predicates")
    attr=getattr(model,checkpoint_primary_key(model))
    after=await invoke(load,session)
    stmt=AsyncQuery(model,session).where(*predicates)._scoped().order_by(attr.asc()).limit(size)
    if after is not None:stmt=stmt.where(attr>after)
    rows=tuple((await session.scalars(stmt)).all())
    if not rows:return CheckpointResult(0,0,after)
    key=checkpoint_page_validate(model,rows,after,size=size)
    async with async_savepoint_scope(session):
        await invoke(handler,session,rows)
        if await invoke(save,session,after,key) is not True:
            raise RuntimeError("Checkpoint conflict")
        await session.flush()
    return CheckpointResult(len(rows),1,key)
