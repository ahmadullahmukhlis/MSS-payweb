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
