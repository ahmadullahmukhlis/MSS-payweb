"""Run pytest with an optional console summary, retaining pytest's native reports."""
import subprocess
import sys
from time import perf_counter
from .cli_presentation import color_enabled, paint

OUTCOMES={0:"Passed",1:"Tests failed",2:"Interrupted",3:"Internal error",4:"Usage error",5:"No tests collected"}

def run_tests(arguments=(), *, summary=True, color_mode=None, stream=None, runner=None, clock=perf_counter):
    stream=sys.stdout if stream is None else stream
    runner=subprocess.call if runner is None else runner
    color=color_enabled(stream,color_mode)
    command=[sys.executable,"-m","pytest",*arguments]
    if summary:
        print(paint("MSS PayWeb · Application tests","1;32",color),file=stream,flush=True)
        print(file=stream,flush=True)
    start=clock()
    code=runner(command)
    duration=max(0,round((clock()-start)*1000))
    if summary:
        label=OUTCOMES.get(code,"Terminated" if code<0 else "Runner failed")
        print(file=stream)
        print(paint(label,"1;32" if code==0 else "1;33" if code==5 else "1;31",color),file=stream)
        print(f"Duration: {duration} ms · Exit code: {code}",file=stream,flush=True)
    return code


def test_outcome(code):
    if type(code) is not int: raise ValueError('Invalid exit code')
    return OUTCOMES.get(code,'Terminated' if code<0 else 'Runner failed')


def test_exit_report(code,duration_ms):
    if type(duration_ms) is not int or duration_ms<0: raise ValueError('Invalid duration')
    return {'exit_code':code,'outcome':test_outcome(code),'success':code==0,'duration_ms':duration_ms,'signal':-code if code<0 else None}


def pytest_arguments(arguments):
    from itertools import islice
    if isinstance(arguments,(str,bytes)): raise ValueError('Expected argument sequence')
    rows=tuple(islice(arguments,129))
    if len(rows)>128 or any(not isinstance(v,str) or not v or len(v)>4096 or chr(0) in v for v in rows): raise ValueError('Invalid pytest arguments')
    return rows


def pytest_command(arguments=()):
    return [sys.executable,'-m','pytest',*pytest_arguments(arguments)]


def run_test_report(arguments=(),*,runner=None,clock=perf_counter):
    from math import isfinite
    runner=subprocess.call if runner is None else runner
    if not callable(runner) or not callable(clock): raise TypeError('Expected runner and clock')
    command=pytest_command(arguments);start=clock();code=runner(command);elapsed=clock()-start
    if not isfinite(elapsed) or elapsed<0: raise ValueError('Invalid duration')
    return test_exit_report(code,round(elapsed*1000))


def require_test_success(report):
    if not isinstance(report,dict) or report.get('success') is not True or type(report.get('exit_code')) is not int or report['exit_code']!=0: raise RuntimeError('Test execution unsuccessful')
    return report


def test_report_json(report):
    import json
    if not isinstance(report,dict): raise ValueError('Invalid report')
    return json.dumps(test_exit_report(report['exit_code'],report['duration_ms']),separators=(',',':'))


def test_suite_report(reports):
    from itertools import islice
    rows=tuple(islice(reports,101))
    if len(rows)>100: raise ValueError('Suite budget exceeded')
    rows=tuple(test_exit_report(r['exit_code'],r['duration_ms']) for r in rows)
    return {'suites':len(rows),'passed':sum(r['success'] for r in rows),'failed':sum(not r['success'] for r in rows),'duration_ms':sum(r['duration_ms'] for r in rows),'success':bool(rows) and all(r['success'] for r in rows)}


def run_test_suites(suites,*,runner=None,clock=perf_counter,fail_fast=False):
    if not isinstance(suites,(list,tuple)) or not 1<=len(suites)<=100 or type(fail_fast) is not bool: raise ValueError('Invalid suites')
    commands=tuple(pytest_arguments(s) for s in suites);rows=[]
    for args in commands:
        row=run_test_report(args,runner=runner,clock=clock);rows.append(row)
        if fail_fast and not row['success']: break
    return {**test_suite_report(rows),'reports':tuple(rows),'skipped':len(commands)-len(rows)}


def test_exit_status(reports):
    summary=test_suite_report(reports)
    return 0 if summary['success'] else 1

def named_suite_plan(suites):
    import re
    if not isinstance(suites,dict) or not 1<=len(suites)<=100:raise ValueError("Invalid named suites")
    if any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}",k) for k in suites):raise ValueError("Invalid suite name")
    return {k:pytest_arguments(v) for k,v in suites.items()}

def named_suite_selection(suites,names=None):
    from itertools import islice
    suites=named_suite_plan(suites)
    if names is None:return suites
    if isinstance(names,(str,bytes)):raise ValueError("Expected suite names")
    rows=tuple(islice(names,101))
    if not rows or len(rows)>100 or len(set(rows))!=len(rows) or any(k not in suites for k in rows):raise ValueError("Invalid selection")
    return {k:suites[k] for k in rows}

def named_suite_commands(suites,names=None):
    return {k:pytest_command(v) for k,v in named_suite_selection(suites,names).items()}

def named_suite_run(suites,*,names=None,runner=None,clock=perf_counter,fail_fast=False):
    if type(fail_fast) is not bool:raise ValueError("Invalid fail-fast flag")
    plan=named_suite_selection(suites,names);reports={}
    for name,args in plan.items():
        row=run_test_report(args,runner=runner,clock=clock);reports[name]=row
        if fail_fast and not row["success"]:break
    return {"reports":reports,"skipped":tuple(k for k in plan if k not in reports),**test_suite_report(reports.values())}

def named_suite_failures(report):
    return tuple(k for k,v in report["reports"].items() if not test_exit_report(v["exit_code"],v["duration_ms"])["success"])

def named_suite_retry(suites,report,*,runner=None,clock=perf_counter):
    failed=named_suite_failures(report)
    if not failed:return {"reports":{},"skipped":(),**test_suite_report(())}
    return named_suite_run(suites,names=failed,runner=runner,clock=clock)

def named_suite_require(report,required):
    if not isinstance(required,(list,tuple)) or not required:raise ValueError("Expected required suites")
    if any(k not in report["reports"] or report["reports"][k]["exit_code"]!=0 for k in required):raise RuntimeError("Required test suites did not pass")
    return report

def named_suite_durations(report):
    return {k:test_exit_report(v["exit_code"],v["duration_ms"])["duration_ms"] for k,v in report["reports"].items()}

def named_suite_compare(previous,current):
    a,b=previous["reports"],current["reports"]
    return {"regressed":tuple(k for k in a.keys()&b.keys() if a[k]["exit_code"]==0 and b[k]["exit_code"]!=0),"recovered":tuple(k for k in a.keys()&b.keys() if a[k]["exit_code"]!=0 and b[k]["exit_code"]==0),"missing":tuple(sorted(a.keys()-b.keys()))}

def named_suite_json(report):
    import json
    return json.dumps({"reports":{k:test_exit_report(v["exit_code"],v["duration_ms"]) for k,v in report["reports"].items()},"skipped":list(report["skipped"])},sort_keys=True)



def named_suite_select(suites,names):
    plan=named_suite_plan(suites)
    return {name:plan[name] for name in dict.fromkeys(names)}


def named_suite_execute(suites,*,runner,clock,fail_fast=False):
    reports={}
    for name,command in named_suite_commands(suites).items():
        start=clock()
        code=runner(command)
        reports[name]=test_exit_report(code,max(0,round((clock()-start)*1000)))
        if fail_fast and code!=0:
            break
    return reports

def named_suite_pending(suites,reports):
    return tuple(name for name in named_suite_plan(suites) if name not in reports)

def named_suite_failed(reports):
    return tuple(name for name,report in reports.items() if report["exit_code"]!=0)

def named_suite_retry_plan(suites,reports):
    return named_suite_select(suites,named_suite_failed(reports))

def named_suite_budget(reports,*,maximum_ms):
    if maximum_ms<0:
        raise ValueError("negative budget")
    elapsed=sum(report["duration_ms"] for report in reports.values())
    return {"duration_ms":elapsed,"maximum_ms":maximum_ms,"within_budget":elapsed<=maximum_ms}

def named_suite_require_complete(suites,reports):
    if named_suite_pending(suites,reports) or named_suite_failed(reports) or set(reports)!=set(suites):
        raise ValueError("suite execution incomplete or failed")
    return reports

def named_suite_summary(suites,reports):
    return {"planned":len(named_suite_plan(suites)),"executed":len(reports),"failed":named_suite_failed(reports),"pending":named_suite_pending(suites,reports)}


# These public reporting helpers are application functions, not pytest tests.
# Keep their API names while preventing accidental discovery through imports.
for _report_helper in (test_outcome,test_exit_report,test_report_json,test_suite_report,test_exit_status):
    _report_helper.__test__=False
del _report_helper
