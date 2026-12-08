def assert_access_matrix(client,cases):
    results=[]
    for case in cases:
        method=case["method"]
        path=case["path"]
        if not isinstance(path,str) or not path.startswith("/") or path.startswith("//"):raise ValueError("Relative route required")
        response=client.request(method,path,headers=case.get("headers"),json=case.get("json"),follow_redirects=False)
        expected=case["status"]
        if response.status_code!=expected:raise AssertionError(f"Access matrix case {len(results)}: expected {expected}, got {response.status_code}")
        results.append(response.status_code)
    return results
