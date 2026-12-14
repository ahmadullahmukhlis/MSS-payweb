import re
def verify_environment(environ,required,*,nonempty=True):
    names=tuple(required)
    if not names or len(set(names))!=len(names) or any(not isinstance(n,str) or not re.fullmatch("[A-Z_][A-Z0-9_]*",n) for n in names):raise ValueError("Invalid environment contract")
    missing=[name for name in names if name not in environ or (nonempty and not str(environ[name]).strip())]
    if missing:raise RuntimeError("Missing required environment variables: "+", ".join(sorted(missing)))
    return True
