import subprocess,sys,re
def smoke_import(modules,*,cwd,python=sys.executable,timeout=30):
    names=tuple(modules)
    if not names or len(names)>100 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*",n) for n in names):raise ValueError("Invalid import names")
    if type(timeout) not in (int,float) or not 0<timeout<=300:raise ValueError("Invalid timeout")
    script="import importlib,sys\nfor name in sys.argv[1:]: importlib.import_module(name)"
    result=subprocess.run([python,"-I","-c",script,*names],cwd=cwd,timeout=timeout,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
    return result.returncode==0
