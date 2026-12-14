"""Translate search provider failures into safe public error responses."""
from fastapi import HTTPException
import httpx

def search_result(operation,*,headers):
    if not callable(operation):raise TypeError("Search operation required")
    try:return operation()
    except PermissionError:
        raise HTTPException(403,"Search denied",headers=headers) from None
    except httpx.TimeoutException:
        raise HTTPException(504,"Search provider timed out",headers=headers) from None
    except (httpx.HTTPError,ValueError,TypeError,KeyError):
        raise HTTPException(502,"Search provider unavailable",headers=headers) from None
