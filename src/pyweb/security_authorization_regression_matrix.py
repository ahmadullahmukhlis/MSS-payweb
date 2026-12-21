from itertools import islice
from collections.abc import Mapping

def assert_access_matrix(client,cases):
    if isinstance(cases,(str,bytes)):raise ValueError("Expected test cases")
    raw=tuple(islice(cases,1001))
    if len(raw)>1000:raise ValueError("Access matrix exceeds budget")
    normalized=[]
    for case in raw:
        if not isinstance(case,Mapping):raise ValueError("Invalid access case")
        method,path,expected=case.get("method"),case.get("path"),case.get("status")
        if not isinstance(method,str) or method not in {"GET","HEAD","OPTIONS","POST","PUT","PATCH","DELETE"} or type(expected) is not int or not 100<=expected<=599:raise ValueError("Invalid access case")
        if not isinstance(path,str) or not 1<=len(path)<=8192 or not path.startswith("/") or path.startswith("//") or chr(92) in path or "#" in path or any(ord(c)<33 or ord(c)==127 for c in path):raise ValueError("Relative route required")
        normalized.append((method,path,expected,case.get("headers"),case.get("json")))
    results=[]
    for method,path,expected,headers,body in normalized:
        response=client.request(method,path,headers=headers,json=body,follow_redirects=False)
        if response.status_code!=expected:raise AssertionError(f"Access matrix case {len(results)}: expected {expected}, got {response.status_code}")
        results.append(response.status_code)
    return results


def access_case(method,path,status,*,headers=None,body=None):
    if method not in ('GET','HEAD','OPTIONS','POST','PUT','PATCH','DELETE') or type(status) is not int or not 100<=status<=599 or not isinstance(path,str) or not 1<=len(path)<=8192 or not path.startswith('/') or path.startswith('//') or chr(92) in path or '#' in path or any(ord(c)<33 or ord(c)==127 for c in path): raise ValueError('Invalid access case')
    if headers is not None and (not isinstance(headers,Mapping) or len(headers)>100 or any(not isinstance(k,str) or not isinstance(v,str) for k,v in headers.items())): raise ValueError('Invalid headers')
    return {'method':method,'path':path,'status':status,'headers':None if headers is None else dict(headers),'json':body}


def guest_cases(routes,*,status=401):
    if not isinstance(routes,(list,tuple)) or len(routes)>1000: raise ValueError('Invalid routes')
    return tuple(access_case(method,path,status) for method,path in routes)


def principal_cases(routes,headers,*,status=200):
    if not isinstance(routes,(list,tuple)) or len(routes)>1000 or not isinstance(headers,Mapping) or not headers: raise ValueError('Invalid principal matrix')
    return tuple(access_case(method,path,status,headers=headers) for method,path in routes)


def ownership_cases(method,own,other,headers,*,allowed=200,denied=403):
    if denied not in (403,404): raise ValueError('Invalid ownership denial')
    return (access_case(method,own,allowed,headers=headers),access_case(method,other,denied,headers=headers))


def method_cases(path,methods,*,status=405,headers=None):
    if not isinstance(methods,(tuple,list)) or len(methods)>7 or len(set(methods))!=len(methods): raise ValueError('Invalid method inventory')
    return tuple(access_case(m,path,status,headers=headers) for m in methods)


def matrix_merge(*groups):
    from itertools import chain
    if not 1<=len(groups)<=32: raise ValueError('Invalid groups')
    rows=tuple(islice(chain.from_iterable(groups),1001))
    if len(rows)>1000 or any(not isinstance(row,Mapping) for row in rows): raise ValueError('Invalid matrix')
    return tuple(access_case(r['method'],r['path'],r['status'],headers=r.get('headers'),body=r.get('json')) for r in rows)


def matrix_status_counts(cases):
    from collections import Counter
    return dict(Counter(r['status'] for r in matrix_merge(cases)))


def matrix_coverage(cases,routes):
    rows=matrix_merge(cases)
    if not isinstance(routes,(list,tuple)) or len(routes)>1000: raise ValueError('Invalid routes')
    covered={(r['method'],r['path']) for r in rows};expected={tuple(r) for r in routes}
    return {'missing':tuple(sorted(expected-covered)),'extra':tuple(sorted(covered-expected))}


def assert_matrix_no_store(client,cases):
    rows=matrix_merge(cases);result=[]
    for row in rows:
        response=client.request(row['method'],row['path'],headers=row['headers'],json=row['json'],follow_redirects=False)
        if response.status_code!=row['status'] or 'no-store' not in {v.strip().lower() for v in response.headers.get('cache-control','').split(',')}: raise AssertionError('Unexpected response or cache policy')
        result.append(response.status_code)
    return result


def matrix_report(client,cases):
    rows=matrix_merge(cases);statuses=assert_access_matrix(client,rows)
    return {'count':len(rows),'statuses':tuple(statuses),'expected':matrix_status_counts(rows)}
