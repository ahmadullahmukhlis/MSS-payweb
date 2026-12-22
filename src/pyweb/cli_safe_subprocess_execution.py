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

def subprocess_environment(values,allowed):
    import re
    if not isinstance(values,dict) or not isinstance(allowed,(tuple,list)) or len(allowed)>100 or len(set(allowed))!=len(allowed):raise ValueError("Invalid environment policy")
    if any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",k) for k in allowed):raise ValueError("Invalid environment name")
    result={}
    for name in allowed:
        if name not in values:continue
        value=values[name]
        if not isinstance(value,str) or len(value)>32768 or "\x00" in value:raise ValueError("Invalid environment value")
        result[name]=value
    return result

def subprocess_policy_plan(argv,*,cwd,root,allowed,environment=None,environment_names=(),timeout=30):
    return {**command_plan(argv,cwd=cwd,root=root,allowed=allowed,timeout=timeout),"env":subprocess_environment({} if environment is None else environment,environment_names)}

def subprocess_execute_plan(plan):
    import time
    start=time.monotonic()
    try:
        result=subprocess.run(list(plan["argv"]),cwd=plan["cwd"],env=plan["env"],timeout=plan["timeout"],shell=False,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
        return {**exit_report(result.returncode),"timed_out":False,"seconds":time.monotonic()-start}
    except subprocess.TimeoutExpired:
        return {"success":False,"timed_out":True,"seconds":time.monotonic()-start}

def subprocess_run_policy(argv,**options):
    return subprocess_execute_plan(subprocess_policy_plan(argv,**options))

def subprocess_require_policy(argv,**options):
    report=subprocess_run_policy(argv,**options)
    if not report["success"]:raise RuntimeError("Subprocess policy execution failed")
    return report

def subprocess_batch_plans(commands,*,maximum=20,total_timeout=300):
    if not isinstance(commands,(tuple,list)) or type(maximum) is not int or not 1<=maximum<=100 or not 1<=len(commands)<=maximum:raise ValueError("Invalid command batch")
    validate_timeout(total_timeout)
    plans=tuple(subprocess_policy_plan(**row) for row in commands)
    if sum(p["timeout"] for p in plans)>total_timeout:raise ValueError("Batch timeout budget exceeded")
    return plans

def subprocess_batch_run(commands,*,maximum=20,total_timeout=300,stop_on_failure=True):
    if type(stop_on_failure) is not bool:raise ValueError("Invalid stop policy")
    plans=subprocess_batch_plans(commands,maximum=maximum,total_timeout=total_timeout)
    reports=[]
    for plan in plans:
        report=subprocess_execute_plan(plan);reports.append(report)
        if stop_on_failure and not report["success"]:break
    return {"reports":tuple(reports),"skipped":len(plans)-len(reports)}

def subprocess_batch_summary(result):
    reports=result["reports"];skipped=result["skipped"]
    return {"success":bool(reports) and not skipped and all(r["success"] for r in reports),"completed":len(reports),"failed":sum(not r["success"] for r in reports),"skipped":skipped}

def subprocess_redacted_plan(argv,**options):
    plan=subprocess_policy_plan(argv,**options)
    return {"executable":plan["argv"][0],"argument_count":len(plan["argv"])-1,"timeout":plan["timeout"],"environment_names":tuple(sorted(plan["env"]))}

def subprocess_require_batch(commands,**options):
    result=subprocess_batch_run(commands,**options)
    if not subprocess_batch_summary(result)["success"]:raise RuntimeError("Command batch failed")
    return result
