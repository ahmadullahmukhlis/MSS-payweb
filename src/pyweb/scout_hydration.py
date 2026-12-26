"""Treat search hits as candidate IDs, never authoritative record permissions."""
from sqlalchemy import select,inspect
from .database import Model
from .orm_tools import global_predicates,sync_call
from sqlalchemy.sql.elements import ColumnElement
from .scout import MeiliEngine
from .scout_collection_engine import CollectionEngine
def _search_models_page(db,engine,model,principal,term,*,scope,project,limit=20,offset=0,filters=(),sort=()):
    if not isinstance(engine,(MeiliEngine,CollectionEngine)) or not isinstance(model,type) or not issubclass(model,Model) or not callable(scope) or not callable(project):raise TypeError("Explicit model scope and projection required")
    if type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or not 0<=offset<=10000:raise ValueError('Invalid search page')
    keys=inspect(model).primary_key
    if len(keys)!=1 or keys[0].type.python_type is not int:raise ValueError("Integer primary key required")
    pk=getattr(model,inspect(model).get_property_by_column(keys[0]).key)
    predicate=sync_call(scope,principal)
    if not isinstance(predicate,ColumnElement):raise PermissionError("Scope required")
    options={}
    if filters or sort:
        if not isinstance(engine,MeiliEngine):raise ValueError("Structured query requires Meilisearch")
        options={"filters":filters,"sort":sort}
    hits=engine.search(term,limit=limit,offset=offset,fields=['id'],**options)
    if not isinstance(hits,list) or len(hits)>limit:raise ValueError('Invalid search hit inventory')
    ids=[];seen=set()
    for hit in hits:
        if not isinstance(hit,dict):raise ValueError('Invalid search hit')
        raw=hit.get("id")
        if not isinstance(raw,str) or not raw.isascii() or not raw.isdecimal() or len(raw)>19 or not 1<=int(raw)<2**63:raise ValueError("Invalid search result identity")
        identity=int(raw)
        if str(identity)!=raw or identity in seen:raise ValueError("Duplicate or ambiguous search identity")
        seen.add(identity);ids.append(identity)
    if not ids:return [],False
    stmt=select(model).where(predicate,pk.in_(ids))
    if hasattr(model,"deleted_at"):stmt=stmt.where(model.deleted_at.is_(None))
    with db.transaction() as s:
        stmt=stmt.where(*global_predicates(model,s))
        rows={getattr(r,pk.key):r for r in s.scalars(stmt).unique()}
        return [sync_call(project,rows[i]) for i in ids if i in rows],len(ids)==limit

def search_models(db,engine,model,principal,term,*,scope,project,limit=20,offset=0):
    rows,_=_search_models_page(db,engine,model,principal,term,scope=scope,project=project,limit=limit,offset=offset)
    return rows

def hydration_page_policy(limit,offset):
    if type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or not 0<=offset<=10000:raise ValueError('Invalid search page')
    return {'limit':limit,'offset':offset}

def hydration_hit_identities(hits,*,limit=100):
    if type(limit) is not int or not 1<=limit<=100 or not isinstance(hits,list) or len(hits)>limit:raise ValueError('Invalid hit inventory')
    ids=[]
    for hit in hits:
        raw=hit.get('id') if isinstance(hit,dict) else None
        if not isinstance(raw,str) or not raw.isascii() or not raw.isdecimal() or len(raw)>19 or not 1<=int(raw)<2**63 or str(int(raw))!=raw or int(raw) in ids:raise ValueError('Invalid hit identity')
        ids.append(int(raw))
    return tuple(ids)

def hydration_projection_order(identities,rows,project):
    if not callable(project) or not isinstance(rows,dict):raise TypeError('Projection and row mapping required')
    if not isinstance(identities,(tuple,list)) or len(identities)>100 or len(set(identities))!=len(identities) or any(type(i) is not int or i<=0 for i in identities):raise ValueError('Invalid identities')
    return [sync_call(project,rows[i]) for i in identities if i in rows]

def hydration_search_page(db,engine,model,principal,term,*,scope,project,limit=20,offset=0,filters=(),sort=()):
    options=hydration_page_policy(limit,offset)
    rows,has_more=_search_models_page(db,engine,model,principal,term,scope=scope,project=project,filters=filters,sort=sort,**options)
    return {'data':rows,'offset':offset,'limit':limit,'returned':len(rows),'next_offset':offset+limit if has_more and offset+limit<=10000 else None}

def hydration_search_pages(db,engine,model,principal,term,*,scope,project,limit=20,offset=0,max_pages=5):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError('Invalid page budget')
    for _ in range(max_pages):
        page=hydration_search_page(db,engine,model,principal,term,scope=scope,project=project,limit=limit,offset=offset)
        yield page
        if page['next_offset'] is None:return
        offset=page['next_offset']

def hydration_collect(pages,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError('Invalid row budget')
    result=[];last=None;count=0
    for page in islice(pages,101):
        if count>=100 or not isinstance(page,dict) or not isinstance(page.get('data'),list):raise ValueError('Invalid pages')
        hydration_page_policy(page['limit'],page['offset'])
        if len(page['data'])>page['limit'] or last is not None and page['offset']!=last:raise ValueError('Invalid page sequence')
        if count and last is None:raise ValueError('Page follows terminal offset')
        following=page['next_offset']
        if following is not None and (type(following) is not int or following!=page['offset']+page['limit'] or following>10000):
            raise ValueError('Invalid next offset')
        result.extend(page['data']);last=following;count+=1
        if len(result)>maximum:raise ValueError('Row budget exceeded')
    return {'data':result,'pages':count,'next_offset':last}

def hydration_search_collect(db,engine,model,principal,term,*,maximum=1000,**options):
    return hydration_collect(hydration_search_pages(db,engine,model,principal,term,**options),maximum=maximum)

def hydration_page_report(page):
    hydration_collect([page])
    return {'offset':page['offset'],'returned':len(page['data']),'limit':page['limit'],'next_offset':page['next_offset']}

def hydration_first(db,engine,model,principal,term,*,scope,project,limit=20,offset=0):
    page=hydration_search_page(db,engine,model,principal,term,scope=scope,project=project,limit=limit,offset=offset)
    return next(iter(page['data']),None)

def hydration_require_results(result,minimum=1):
    if type(minimum) is not int or minimum<0 or not isinstance(result,dict) or not isinstance(result.get('data'),list):raise ValueError('Invalid result contract')
    if len(result['data'])<minimum:raise LookupError('Insufficient authorized search results')
    return result
