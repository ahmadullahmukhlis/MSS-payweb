import subprocess
def run_command(argv,*,cwd,timeout=30):
    if not isinstance(argv,(list,tuple)) or not argv or any(not isinstance(v,str) or not v or "\x00" in v for v in argv):raise ValueError("Invalid command")
    if type(timeout) not in (int,float) or not 0<timeout<=300:raise ValueError("Invalid timeout")
    result=subprocess.run(list(argv),cwd=cwd,timeout=timeout,shell=False,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
    return result.returncode

def validate_argv(argv):
    if not isinstance(argv,(tuple,list)) or not 1<=len(argv)<=128 or any(not isinstance(v,str) or not v or len(v)>4096 or "\x00" in v for v in argv):
        raise ValueError("Invalid argv")
    return tuple(argv)

def validate_timeout(timeout):
    import math
    if type(timeout) not in (int,float) or not 0<timeout<=300 or not math.isfinite(timeout):
        raise ValueError("Invalid timeout")
    return timeout

def resolve_executable(argv,allowed):
    from pathlib import Path
    argv=validate_argv(argv)
    if not isinstance(allowed,(list,tuple)) or not 1<=len(allowed)<=100:
        raise ValueError("Invalid executable allowlist")
    paths=tuple(Path(p) for p in allowed)
    if any(not p.is_absolute() for p in paths):
        raise ValueError("Absolute executable paths required")
    executable=Path(argv[0])
    if not executable.is_absolute() or executable.resolve() not in {p.resolve() for p in paths}:
        raise PermissionError("Executable not allowed")
    return (str(executable.resolve()),*argv[1:])

def resolve_workdir(cwd,root):
    from pathlib import Path
    root=Path(root).resolve();cwd=Path(cwd).resolve()
    if not cwd.is_relative_to(root) or not cwd.is_dir():
        raise ValueError("Invalid working directory")
    return cwd

def command_plan(argv,*,cwd,root,allowed,timeout=30):
    return {"argv":resolve_executable(argv,allowed),"cwd":resolve_workdir(cwd,root),"timeout":validate_timeout(timeout)}

def run_checked(argv,*,cwd,root,allowed,timeout=30):
    plan=command_plan(argv,cwd=cwd,root=root,allowed=allowed,timeout=timeout)
    return run_command(plan["argv"],cwd=plan["cwd"],timeout=plan["timeout"])

def require_success(returncode):
    if type(returncode) is not int:
        raise ValueError("Invalid exit status")
    if returncode!=0:
        raise RuntimeError("Command failed")
    return returncode

def run_required(argv,**options):
    return require_success(run_checked(argv,**options))

def exit_report(returncode):
    if type(returncode) is not int:
        raise ValueError("Invalid exit status")
    return {"returncode":returncode,"success":returncode==0,"signal":-returncode if returncode<0 else None}

def run_report(argv,**options):
    import time
    start=time.monotonic()
    try:
        return {**exit_report(run_checked(argv,**options)),"timed_out":False,"seconds":time.monotonic()-start}
    except subprocess.TimeoutExpired:
        return {"success":False,"timed_out":True,"seconds":time.monotonic()-start}
