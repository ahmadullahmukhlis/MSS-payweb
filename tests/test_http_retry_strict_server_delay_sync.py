from pyweb.http_retry_policy import RetryPolicy
import httpx

def test_respect_server_delay():
    calls=[]
    response=httpx.Response(503,headers={"Retry-After":"60"})
    policy=RetryPolicy(respect_retry_after=True,maximum_delay=5)
    assert policy.execute_strict("GET",lambda:response,wait=calls.append) is response
    assert not calls

def test_retry_and_duplicate_headers():
    first=httpx.Response(503,headers={"Retry-After":"2"})
    final=httpx.Response(200)
    rows=iter([first,final])
    waits=[]
    policy=RetryPolicy(respect_retry_after=True)
    assert policy.execute_strict("GET",lambda:next(rows),wait=waits.append) is final
    assert waits==[2]
    ambiguous=httpx.Response(503,headers=[("Retry-After","1"),("Retry-After","2")])
    assert policy.execute_strict("GET",lambda:ambiguous,wait=waits.append) is ambiguous
    assert waits==[2]
