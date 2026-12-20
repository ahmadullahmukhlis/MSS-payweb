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
