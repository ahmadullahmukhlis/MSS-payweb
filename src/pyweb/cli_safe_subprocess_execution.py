import subprocess
def run_command(argv,*,cwd,timeout=30):
    if not isinstance(argv,(list,tuple)) or not argv or any(not isinstance(v,str) or not v or "\x00" in v for v in argv):raise ValueError("Invalid command")
    if type(timeout) not in (int,float) or not 0<timeout<=300:raise ValueError("Invalid timeout")
    result=subprocess.run(list(argv),cwd=cwd,timeout=timeout,shell=False,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
    return result.returncode
