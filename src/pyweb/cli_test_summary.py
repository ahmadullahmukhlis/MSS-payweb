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
