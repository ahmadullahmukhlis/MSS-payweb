"""Read only explicitly selected fields from an existing tenant-scoped query."""
from .mongo_query import Query
def projected_page(query,fields,*,after=None,limit=20):
    if not isinstance(query,Query):raise TypeError("Query required")
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=32 or any(not isinstance(f,str) or f not in query.store.fields for f in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid projection")
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page size")
    projection={"_id":1,"version":1,**{f:1 for f in fields}}
    rows=list(query.store.collection.find(query.predicate(after),projection).sort("_id",1).limit(limit+1))
    result=[]
    for row in rows[:limit]:
        item=query.store._public(row)
        result.append({"id":item["id"],"version":item["version"],**{f:item[f] for f in fields if f in item}})
    return {"data":result,"next_after":result[-1]["id"] if len(rows)>limit else None}

def projection_fields(query,fields):
    if not isinstance(query,Query):raise TypeError('Query required')
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=32 or any(not isinstance(f,str) or f not in query.store.fields for f in fields) or len(set(fields))!=len(fields):raise ValueError('Invalid projection')
    return tuple(fields)

def projection_document(query,fields):
    return {'_id':1,'version':1,**dict.fromkeys(projection_fields(query,fields),1)}

def projection_row(row,fields):
    if not isinstance(row,dict) or not {'id','version'}<=row.keys():raise ValueError('Invalid public row')
    if not isinstance(fields,(list,tuple)) or any(not isinstance(f,str) for f in fields):raise ValueError('Invalid fields')
    return {'id':row['id'],'version':row['version'],**{f:row[f] for f in fields if f in row and f not in ('id','version')}}

def projection_page_rows(page):
    if not isinstance(page,dict) or not isinstance(page.get('data'),list) or 'next_after' not in page:raise ValueError('Invalid page')
    return tuple(page['data'])

def projection_cursor(page):
    projection_page_rows(page)
    return page['next_after']

def projected_pages(query,fields,*,limit=20,max_pages=10,after=None):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError('Invalid page budget')
    projection_fields(query,fields)
    for _ in range(max_pages):
        page=projected_page(query,fields,after=after,limit=limit)
        yield page
        cursor=projection_cursor(page)
        if cursor is None:return
        if cursor==after:raise RuntimeError('Nonadvancing cursor')
        after=cursor

def projected_collect(query,fields,*,limit=20,max_pages=10,after=None):
    rows=[]
    for page in projected_pages(query,fields,limit=limit,max_pages=max_pages,after=after):rows.extend(projection_page_rows(page))
    return rows

def projection_missing(row,fields):
    if not isinstance(row,dict) or not isinstance(fields,(list,tuple)):raise ValueError('Invalid projection')
    return tuple(f for f in fields if f not in row)

def projection_require(row,fields):
    if projection_missing(row,fields):raise ValueError('Incomplete projection')
    return projection_row(row,fields)

def projected_first(query,fields,*,after=None):
    rows=projected_page(query,fields,after=after,limit=1)['data']
    return rows[0] if rows else None
