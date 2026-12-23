"""Translate search provider failures into safe public error responses."""
from fastapi import HTTPException
import httpx

def search_result(operation,*,headers):
    if not callable(operation):raise TypeError("Search operation required")
    try:
        from .orm_tools import sync_call
        return sync_call(operation)
    except PermissionError:
        raise HTTPException(403,"Search denied",headers=headers) from None
    except httpx.TimeoutException:
        raise HTTPException(504,"Search provider timed out",headers=headers) from None
    except (httpx.HTTPError,ValueError,TypeError,KeyError):
        raise HTTPException(502,"Search provider unavailable",headers=headers) from None


async def async_search_result(operation,*,headers):
    from inspect import isawaitable
    if not callable(operation):raise TypeError("Search operation required")
    try:
        pending=operation()
        if not isawaitable(pending):raise TypeError("Expected awaitable search result")
        return await pending
    except PermissionError:
        raise HTTPException(403,"Search denied",headers=headers) from None
    except httpx.TimeoutException:
        raise HTTPException(504,"Search provider timed out",headers=headers) from None
    except (httpx.HTTPError,ValueError,TypeError,KeyError):
        raise HTTPException(502,"Search provider unavailable",headers=headers) from None

def provider_failure(error):
    if isinstance(error,PermissionError):return {'status':403,'message':'Search denied','retryable':False}
    if isinstance(error,httpx.TimeoutException):return {'status':504,'message':'Search provider timed out','retryable':True}
    if isinstance(error,httpx.HTTPStatusError):return {'status':502,'message':'Search provider unavailable','retryable':error.response.status_code in (429,502,503,504)}
    if isinstance(error,httpx.TransportError):return {'status':502,'message':'Search provider unavailable','retryable':True}
    if isinstance(error,(httpx.HTTPError,ValueError,TypeError,KeyError)):return {'status':502,'message':'Search provider unavailable','retryable':False}
    raise error

def safe_failure_response(error,*,headers=None):
    row=provider_failure(error)
    return HTTPException(row['status'],row['message'],headers=headers)

def provider_attempt(operation):
    from .orm_tools import sync_call
    try:return {'ok':True,'value':sync_call(operation)}
    except (PermissionError,httpx.HTTPError,ValueError,TypeError,KeyError) as e:return {'ok':False,'failure':provider_failure(e)}

async def provider_attempt_async(operation):
    import inspect
    try:
        pending=operation()
        if not inspect.isawaitable(pending):raise TypeError('Expected awaitable')
        return {'ok':True,'value':await pending}
    except (PermissionError,httpx.HTTPError,ValueError,TypeError,KeyError) as e:return {'ok':False,'failure':provider_failure(e)}

def fallback_operations(operations,*,maximum=5):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10:raise ValueError('Invalid fallback budget')
    ops=tuple(islice(operations,maximum+1))
    if not ops or len(ops)>maximum or any(not callable(op) for op in ops):raise ValueError('Invalid provider selection')
    return ops

def search_fallback(operations,*,headers=None,maximum=5):
    for op in fallback_operations(operations,maximum=maximum):
        result=provider_attempt(op)
        if result['ok']:return result['value']
        failure=result['failure']
        if not failure['retryable']:break
    raise HTTPException(failure['status'],failure['message'],headers=headers)

async def search_fallback_async(operations,*,headers=None,maximum=5):
    for op in fallback_operations(operations,maximum=maximum):
        result=await provider_attempt_async(op)
        if result['ok']:return result['value']
        failure=result['failure']
        if not failure['retryable']:break
    raise HTTPException(failure['status'],failure['message'],headers=headers)

def search_error_document(error):
    row=provider_failure(error)
    return {'error':row['message'],'status':row['status'],'retryable':row['retryable']}

def search_fallback_report(operations,*,maximum=5):
    history=[]
    for op in fallback_operations(operations,maximum=maximum):
        result=provider_attempt(op)
        if result['ok']:return {'ok':True,'value':result['value'],'failures':history}
        failure=result['failure'];history.append(failure)
        if not failure['retryable']:break
    return {'ok':False,'failures':history}

def require_search_result(report,*,headers=None):
    if report['ok']:return report['value']
    failure=report['failures'][-1]
    raise HTTPException(failure['status'],failure['message'],headers=headers)
