from fastapi import Request,HTTPException

def query_policy(*,allowed,repeatable=()):
    allowed=frozenset(allowed)
    repeatable=frozenset(repeatable)
    if not repeatable<=allowed:raise ValueError("Unknown repeatable parameters")
    async def validate(request:Request):
        seen=set()
        for key,value in request.query_params.multi_items():
            if key not in allowed or (key in seen and key not in repeatable):raise HTTPException(400,"Unexpected query parameter")
            seen.add(key)
        return request.query_params
    return validate
