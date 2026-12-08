import re

def include_version(router,child,version,*,prefix="/api",dependencies=None):
    if not isinstance(version,str) or not re.fullmatch(r"v[1-9][0-9]{0,3}",version):raise ValueError("Invalid API version")
    if not isinstance(prefix,str) or not prefix.startswith("/") or "{" in prefix or "}" in prefix:raise ValueError("Invalid prefix")
    router.include_router(child,prefix=prefix.rstrip("/")+"/"+version,dependencies=dependencies or [])
    return router
