import os,sys,platform,shutil,time
from pathlib import Path
def python_version():return platform.python_version()
def implementation():return platform.python_implementation()
def platform_name():return platform.system()
def machine_name():return platform.machine()
def process_id():return os.getpid()
def parent_process_id():return os.getppid()
def cpu_count():return os.cpu_count()
def monotonic_ms():return time.monotonic()*1000
def disk_total(path):return shutil.disk_usage(path).total
def disk_free(path):return shutil.disk_usage(path).free
def disk_used_percent(path):
    usage=shutil.disk_usage(path)
    return 100*usage.used/usage.total if usage.total else 0
def runtime_report(path):
    return {"python":python_version(),"implementation":implementation(),"platform":platform_name(),"machine":machine_name(),"cpu_count":cpu_count(),"disk_free":disk_free(path)}
