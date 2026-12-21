"""Validate page data before assembling a public pagination envelope."""
from itertools import islice
from .pagination_links import page_count, item_bounds, paginated_resource


def checked_resource(items, *, total, page, size, url, serialize, maximum_size=100):
    """Build a resource only when the supplied rows match the declared page."""
    if type(maximum_size) is not int or not 1 <= maximum_size <= 10000:
        raise ValueError("Invalid maximum page size")
    last = page_count(total, size)
    if type(page) is not int or not 1 <= page <= last:
        raise ValueError("Page outside inventory")
    if size > maximum_size:
        raise ValueError("Page size exceeds policy")
    if not callable(serialize):
        raise TypeError("Expected serializer")
    first, end = item_bounds(total, page, size)
    expected = 0 if first is None else end - first + 1
    rows = list(islice(items, expected + 1))
    if len(rows) != expected:
        raise ValueError("Page row count differs from metadata")
    return paginated_resource(rows, total, page, size, url, serialize)


def expected_page_rows(total,page,size,*,maximum_size=100):
    if type(maximum_size) is not int or not 1<=maximum_size<=10000: raise ValueError('Invalid maximum')
    last=page_count(total,size)
    if type(page) is not int or not 1<=page<=last or size>maximum_size: raise ValueError('Invalid page')
    a,b=item_bounds(total,page,size)
    return 0 if a is None else b-a+1


def checked_page_items(items,*,total,page,size,maximum_size=100):
    expected=expected_page_rows(total,page,size,maximum_size=maximum_size);rows=tuple(islice(items,expected+1))
    if len(rows)!=expected: raise ValueError('Page count mismatch')
    return rows


def page_identity_contract(items,identity,**policy):
    if not callable(identity): raise TypeError('Expected identity callback')
    rows=checked_page_items(items,**policy);keys=[identity(v) for v in rows]
    if None in keys or len(set(keys))!=len(keys): raise ValueError('Invalid page identities')
    return rows


def page_resource_with_identity(items,*,identity,total,page,size,url,serialize,maximum_size=100):
    rows=page_identity_contract(items,identity,total=total,page=page,size=size,maximum_size=maximum_size)
    return checked_resource(rows,total=total,page=page,size=size,url=url,serialize=serialize,maximum_size=maximum_size)


def page_resource_json(items,*,maximum_bytes=1048576,**options):
    import json
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=16777216: raise ValueError('Invalid JSON budget')
    raw=json.dumps(checked_resource(items,**options),allow_nan=False,ensure_ascii=False,separators=(',',':')).encode()
    if len(raw)>maximum_bytes: raise ValueError('Page exceeds byte budget')
    return raw


def page_resource_response(items,**options):
    from starlette.responses import Response
    return Response(page_resource_json(items,**options),media_type='application/json')


def page_resource_private_response(items,**options):
    response=page_resource_response(items,**options);response.headers['Cache-Control']='no-store'
    return response


def page_resource_empty(*,url,size=20,serialize=lambda v:v):
    return checked_resource([],total=0,page=1,size=size,url=url,serialize=serialize)


def page_resource_report(items,*,total,page,size,maximum_size=100):
    rows=checked_page_items(items,total=total,page=page,size=size,maximum_size=maximum_size)
    return {'count':len(rows),'total':total,'page':page,'last_page':page_count(total,size),'has_more':page<page_count(total,size)}


def page_resource_factory(*,size,url,serialize,maximum_size=100):
    expected_page_rows(0,1,size,maximum_size=maximum_size)
    if not callable(serialize): raise TypeError('Expected serializer')
    return lambda items,total,page:checked_resource(items,total=total,page=page,size=size,url=url,serialize=serialize,maximum_size=maximum_size)
