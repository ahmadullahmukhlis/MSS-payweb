from itertools import islice
from urllib.parse import quote
from base64 import b64encode
from .security_response_secret_assertion import assert_no_secrets

def assert_private_responses(responses,markers,*,maximum=100,max_body_bytes=1048576,max_total_bytes=None,encoded=False):
    if type(maximum) is not int or not 1<=maximum<=1000 or type(max_body_bytes) is not int or not 1<=max_body_bytes<=10485760 or isinstance(markers,(str,bytes)) or type(encoded) is not bool or (max_total_bytes is not None and (type(max_total_bytes) is not int or not 1<=max_total_bytes<=1073741824)):raise ValueError("Invalid privacy assertion policy")
    values=list(islice(markers,101))
    if not values or len(values)>100 or any(not isinstance(v,str) or not 1<=len(v)<=1024 for v in values):raise ValueError("Invalid synthetic markers")
    variants=set(values)
    if encoded:
        for value in values:
            variants.update((quote(value,safe=""),b64encode(value.encode()).decode("ascii")))
    rows=list(islice(responses,maximum+1))
    if len(rows)>maximum:raise ValueError("Response inventory limit exceeded")
    total=0
    for response in rows:
        body=response.content
        if not isinstance(body,bytes) or len(body)>max_body_bytes:raise ValueError("Response body budget exceeded")
        total+=len(body)
        if max_total_bytes is not None and total>max_total_bytes:raise ValueError("Aggregate response budget exceeded")
        assert_no_secrets(response,values)
        if any(v.encode() in body for v in variants):raise AssertionError("Synthetic secret exposed")
        headers=response.headers
        items=headers.multi_items() if callable(getattr(headers,"multi_items",None)) else headers.items()
        if any(v in value for _,value in items for v in variants):raise AssertionError("Synthetic secret exposed")
    return len(rows)


def privacy_markers(markers):
    if isinstance(markers,(str,bytes)): raise ValueError('Expected markers')
    rows=tuple(islice(markers,101))
    if not 1<=len(rows)<=100 or any(not isinstance(v,str) or not 1<=len(v)<=1024 for v in rows): raise ValueError('Invalid markers')
    return rows


def privacy_response_sizes(responses,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid budget')
    rows=tuple(islice(responses,maximum+1))
    if len(rows)>maximum or any(not isinstance(r.content,bytes) for r in rows): raise ValueError('Invalid response inventory')
    return tuple(len(r.content) for r in rows)


def privacy_status_histogram(responses,*,maximum=100):
    from collections import Counter
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid budget')
    rows=tuple(islice(responses,maximum+1))
    if len(rows)>maximum: raise ValueError('Response budget exceeded')
    return dict(Counter(r.status_code for r in rows))


def privacy_require_no_store(responses,*,maximum=100):
    from .security_response_secret_assertion import assert_no_store
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid budget')
    rows=tuple(islice(responses,maximum+1))
    if len(rows)>maximum: raise ValueError('Response budget exceeded')
    for response in rows: assert_no_store(response)
    return rows


def privacy_assert_sensitive_batch(responses,markers,*,maximum=100,encoded=True):
    rows=privacy_require_no_store(responses,maximum=maximum)
    return assert_private_responses(rows,privacy_markers(markers),maximum=maximum,encoded=encoded)


def privacy_assert_headers_absent(responses,names,*,maximum=100):
    if not isinstance(names,(tuple,list)) or len(names)>100 or any(not isinstance(k,str) or not k for k in names) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid policy')
    rows=tuple(islice(responses,maximum+1))
    if len(rows)>maximum: raise ValueError('Response budget exceeded')
    if any(k in r.headers for r in rows for k in names): raise AssertionError('Unexpected response header')
    return len(rows)


def privacy_report_batch(responses,markers,*,maximum=100,encoded=True):
    from .security_response_secret_assertion import privacy_report
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid budget')
    rows=tuple(islice(responses,maximum+1));markers=privacy_markers(markers)
    if len(rows)>maximum: raise ValueError('Response budget exceeded')
    reports=tuple(privacy_report(r,markers,encoded=encoded) for r in rows)
    return {'responses':len(rows),'safe':sum(v['safe'] for v in reports),'unsafe':sum(not v['safe'] for v in reports)}


def privacy_assert_no_redirect_secrets(responses,markers,*,maximum=100):
    from .security_response_secret_assertion import assert_no_secret_redirect
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid budget')
    rows=tuple(islice(responses,maximum+1));markers=privacy_markers(markers)
    if len(rows)>maximum: raise ValueError('Response budget exceeded')
    for row in rows: assert_no_secret_redirect(row,markers)
    return len(rows)


def privacy_assert_response_budget(responses,*,max_total,maximum=100):
    if type(max_total) is not int or max_total<0: raise ValueError('Invalid byte budget')
    sizes=privacy_response_sizes(responses,maximum=maximum)
    if sum(sizes)>max_total: raise AssertionError('Response budget exceeded')
    return sum(sizes)


def privacy_test_callback(markers,*,encoded=True):
    values=privacy_markers(markers)
    return lambda responses:assert_private_responses(responses,values,encoded=encoded)

def privacy_marker_variants(markers,*,encoded=True):
    import json
    from urllib.parse import quote_plus
    from base64 import urlsafe_b64encode
    if type(encoded) is not bool: raise ValueError('Invalid encoding policy')
    values=set(privacy_markers(markers))
    if encoded:
        for v in tuple(values):
            values.update((quote(v,safe=''),quote_plus(v),b64encode(v.encode()).decode(),urlsafe_b64encode(v.encode()).decode().rstrip('='),json.dumps(v,ensure_ascii=True)[1:-1]))
    return tuple(sorted(values))

def privacy_response_components(response,*,maximum=1048576):
    if type(maximum) is not int or not 1<=maximum<=10485760 or not isinstance(response.content,bytes) or len(response.content)>maximum: raise ValueError('Response budget exceeded')
    headers=response.headers;items=headers.multi_items() if callable(getattr(headers,'multi_items',None)) else headers.items();rows=tuple(islice(items,1001))
    if len(rows)>1000 or any(not isinstance(k,str) or not isinstance(v,str) for k,v in rows): raise ValueError('Invalid headers')
    if sum(len(k.encode())+len(v.encode()) for k,v in rows)>maximum: raise ValueError('Header budget exceeded')
    return response.content,rows

def privacy_marker_locations(response,markers,*,encoded=True,maximum=1048576):
    variants=privacy_marker_variants(markers,encoded=encoded);body,headers=privacy_response_components(response,maximum=maximum)
    locations=[]
    if any(v.encode() in body for v in variants): locations.append('body')
    if any(v in k or v in value for k,value in headers for v in variants): locations.append('headers')
    return tuple(locations)

def privacy_require_marker_free(response,markers,**options):
    if privacy_marker_locations(response,markers,**options): raise AssertionError('Synthetic secret exposed')
    return True

def privacy_marker_report(responses,markers,*,maximum=100,encoded=True,max_body_bytes=1048576):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid response budget')
    rows=tuple(islice(responses,maximum+1));markers=privacy_markers(markers)
    if len(rows)>maximum: raise ValueError('Response budget exceeded')
    return tuple({'index':i,'locations':privacy_marker_locations(v,markers,encoded=encoded,maximum=max_body_bytes)} for i,v in enumerate(rows))

def privacy_require_marker_batch(responses,markers,**options):
    rows=privacy_marker_report(responses,markers,**options)
    if any(v['locations'] for v in rows): raise AssertionError('Synthetic secret exposed')
    return len(rows)

def privacy_no_store_report(responses,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid budget')
    rows=tuple(islice(responses,maximum+1))
    if len(rows)>maximum: raise ValueError('Response budget exceeded')
    return tuple(i for i,v in enumerate(rows) if 'no-store' not in {s.strip().lower() for s in v.headers.get('cache-control','').split(',')})

def privacy_require_sensitive_responses(responses,markers,*,maximum=100,**options):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid budget')
    rows=tuple(islice(responses,maximum+1))
    if len(rows)>maximum: raise ValueError('Response budget exceeded')
    if privacy_no_store_report(rows,maximum=maximum): raise AssertionError('Missing no-store')
    return privacy_require_marker_batch(rows,markers,maximum=maximum,**options)

def privacy_marker_summary(responses,markers,**options):
    rows=privacy_marker_report(responses,markers,**options)
    return {'responses':len(rows),'unsafe':tuple(v['index'] for v in rows if v['locations']),'safe':sum(not v['locations'] for v in rows)}

def privacy_require_header_value(response,name,value):
    if not isinstance(name,str) or not name or not isinstance(value,str): raise ValueError('Invalid header expectation')
    if response.headers.get(name)!=value: raise AssertionError('Unexpected header value')
    return True
