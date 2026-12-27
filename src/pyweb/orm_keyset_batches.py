from sqlalchemy import inspect
from itertools import islice

def batches(model,session,*,size=100,after=None,predicates=(),descending=False,max_batches=None):
    if type(size) is not int or not 1<=size<=1000 or type(descending) is not bool or (max_batches is not None and (type(max_batches) is not int or not 1<=max_batches<=100000)):raise ValueError("Invalid batch policy")
    if isinstance(predicates,(str,bytes)):raise ValueError("Invalid predicates")
    predicates=tuple(islice(predicates,101))
    if len(predicates)>100:raise ValueError("Too many predicates")
    mapper=inspect(model)
    keys=mapper.primary_key
    if len(keys)!=1:raise ValueError("Single primary key required")
    key=keys[0];attr=mapper.get_property_by_column(key).key
    emitted=0
    while max_batches is None or emitted<max_batches:
        query=model.query(session).filter(*predicates)
        if after is not None:query=query.filter(key<after if descending else key>after)
        rows=list(session.scalars(query._select().order_by(None).order_by(key.desc() if descending else key.asc()).limit(size)))
        if not rows:break
        after=getattr(rows[-1],attr)
        emitted+=1
        yield rows
        if len(rows)<size:break

def keyset_policy(*,size=100,descending=False,max_batches=10):
    if type(size) is not int or not 1<=size<=1000 or type(descending) is not bool or type(max_batches) is not int or not 1<=max_batches<=1000:raise ValueError('Invalid keyset policy')
    return {'size':size,'descending':descending,'max_batches':max_batches}

def keyset_attribute(model):
    mapper=inspect(model);keys=mapper.primary_key
    if len(keys)!=1:raise ValueError('Single primary key required')
    return mapper.get_property_by_column(keys[0]).key

def keyset_identity(model,row):
    if not isinstance(row,model):raise TypeError('Expected model row')
    value=getattr(row,keyset_attribute(model))
    if value is None:raise ValueError('Missing primary key')
    return value

def keyset_page(model,session,*,size=100,after=None,predicates=(),descending=False):
    policy=keyset_policy(size=size,descending=descending,max_batches=1)
    rows=next(batches(model,session,after=after,predicates=predicates,**policy),[])
    return {'rows':rows,'next_after':keyset_identity(model,rows[-1]) if rows else after,'exhausted':len(rows)<size}

def keyset_pages(model,session,*,size=100,after=None,predicates=(),descending=False,max_batches=10):
    policy=keyset_policy(size=size,descending=descending,max_batches=max_batches);predicates=tuple(islice(predicates,101))
    if len(predicates)>100:raise ValueError('Too many predicates')
    for _ in range(policy['max_batches']):
        page=keyset_page(model,session,size=size,after=after,predicates=predicates,descending=descending)
        yield page
        if page['exhausted']:return
        cursor=page['next_after']
        if cursor==after:raise RuntimeError('Nonadvancing keyset cursor')
        after=cursor

def keyset_checkpoint(model,page,*,descending=False):
    if type(descending) is not bool or not isinstance(page,dict) or set(page)!={'rows','next_after','exhausted'} or type(page['exhausted']) is not bool:raise ValueError('Invalid page')
    return {'model':model.__module__+'.'+model.__qualname__,'key':keyset_attribute(model),'after':page['next_after'],'descending':descending,'exhausted':page['exhausted']}

def keyset_resume(model,session,checkpoint,*,size=100,predicates=()):
    if not isinstance(checkpoint,dict) or set(checkpoint)!={'model','key','after','descending','exhausted'} or checkpoint['model']!=model.__module__+'.'+model.__qualname__ or checkpoint['key']!=keyset_attribute(model) or type(checkpoint['descending']) is not bool or type(checkpoint['exhausted']) is not bool:raise ValueError('Invalid checkpoint')
    if checkpoint['exhausted']:return {'rows':[],'next_after':checkpoint['after'],'exhausted':True}
    return keyset_page(model,session,size=size,predicates=predicates,after=checkpoint['after'],descending=checkpoint['descending'])

def keyset_collect(model,session,*,maximum=1000,**options):
    if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError('Invalid row budget')
    rows=[];checkpoint=None
    for page in keyset_pages(model,session,**options):
        if len(rows)+len(page['rows'])>maximum:raise ValueError('Row budget exceeded')
        rows.extend(page['rows']);checkpoint=keyset_checkpoint(model,page,descending=options.get('descending',False))
    return {'rows':rows,'checkpoint':checkpoint}

def keyset_process(model,session,callback,**options):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Callback required')
    count=0;checkpoint=None
    for page in keyset_pages(model,session,**options):
        for row in page['rows']:sync_call(callback,row);count+=1
        checkpoint=keyset_checkpoint(model,page,descending=options.get('descending',False))
    return {'processed':count,'checkpoint':checkpoint}

def keyset_require_exhausted(result):
    if not isinstance(result,dict) or not isinstance(result.get('checkpoint'),dict) or result['checkpoint'].get('exhausted') is not True:raise RuntimeError('Traversal incomplete')
    return result


async def keyset_async_page(model,session,*,size=100,after=None,predicates=(),descending=False):
    """Reuse the synchronous scoped query in an AsyncSession greenlet."""
    from sqlalchemy.ext.asyncio import AsyncSession
    if not isinstance(session,AsyncSession):raise TypeError("Expected AsyncSession")
    return await session.run_sync(lambda sync_session:keyset_page(model,sync_session,size=size,after=after,predicates=predicates,descending=descending))


async def keyset_async_pages(model,session,*,size=100,after=None,predicates=(),descending=False,max_batches=10):
    policy=keyset_policy(size=size,descending=descending,max_batches=max_batches)
    if isinstance(predicates,(str,bytes)):raise ValueError("Invalid predicates")
    predicates=tuple(islice(predicates,101))
    if len(predicates)>100:raise ValueError("Too many predicates")
    for _ in range(policy["max_batches"]):
        page=await keyset_async_page(model,session,size=size,after=after,predicates=predicates,descending=descending)
        yield page
        if page["exhausted"]:return
        cursor=page["next_after"]
        if cursor is None or cursor==after:raise RuntimeError("Nonadvancing keyset cursor")
        after=cursor


async def keyset_async_collect(model,session,*,maximum=1000,**options):
    """Collect bounded model pages and retain the last resumable checkpoint."""
    from contextlib import aclosing
    if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError("Invalid row budget")
    rows=[]
    checkpoint=None
    async with aclosing(keyset_async_pages(model,session,**options)) as pages:
        async for page in pages:
            if len(rows)+len(page["rows"])>maximum:raise ValueError("Row budget exceeded")
            rows.extend(page["rows"])
            checkpoint=keyset_checkpoint(model,page,descending=options.get("descending",False))
    return {"rows":rows,"checkpoint":checkpoint}


async def keyset_async_process(model,session,callback,**options):
    from inspect import isawaitable
    from contextlib import aclosing
    if not callable(callback):raise TypeError("Callback required")
    count=0
    checkpoint=None
    async with aclosing(keyset_async_pages(model,session,**options)) as pages:
        async for page in pages:
            for row in page["rows"]:
                result=callback(row)
                if isawaitable(result):await result
                count+=1
            checkpoint=keyset_checkpoint(model,page,descending=options.get("descending",False))
    return {"processed":count,"checkpoint":checkpoint}


async def keyset_async_resume(model,session,checkpoint,*,size=100,predicates=()):
    """Resume a validated model-bound checkpoint using AsyncSession."""
    from sqlalchemy.ext.asyncio import AsyncSession
    if not isinstance(session,AsyncSession):raise TypeError("Expected AsyncSession")
    return await session.run_sync(lambda sync:keyset_resume(model,sync,checkpoint,size=size,predicates=predicates))
