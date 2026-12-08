from fastapi import Request,HTTPException

def cookie_guard(*names):
    protected=frozenset(names)
    if not protected or any(not isinstance(n,str) or not n or any(c in n for c in ";= ") for n in protected):raise ValueError("Invalid cookie names")
    async def check(request:Request):
        seen=set()
        for header in request.headers.getlist("cookie"):
            for entry in header.split(";"):
                name,sep,value=entry.strip().partition("=")
                if sep and name in protected:
                    if name in seen:raise HTTPException(400,"Ambiguous cookie")
                    seen.add(name)
    return check
