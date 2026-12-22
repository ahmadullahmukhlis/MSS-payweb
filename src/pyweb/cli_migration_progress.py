"""Migration execution presentation; timing covers the complete operation."""
import json
import sys
from time import perf_counter
from .cli_presentation import color_enabled, paint
from .cli_tables import clean_cell

def run_migration(operation, *, rollback=False, as_json=False, color_mode=None, stream=None, clock=perf_counter):
    stream=sys.stdout if stream is None else stream
    start=clock()
    names=list(operation())
    elapsed=max(0,round((clock()-start)*1000))
    action="Rolled back" if rollback else "Applied"
    if as_json:
        print(json.dumps({"operation":"rollback" if rollback else "upgrade","migrations":names,"count":len(names),"duration_ms":elapsed}),file=stream)
        return names
    color=color_enabled(stream,color_mode)
    print(paint("Database migrations","1;32",color),file=stream)
    print(file=stream)
    if names:
        for name in names:
            print("  "+clean_cell(name)+"  "+paint(action,"32",color),file=stream)
    else:
        print("Nothing to roll back" if rollback else "Nothing to migrate. All migrations are up to date.",file=stream)
    print(file=stream)
    print(action+": "+str(len(names))+" migration(s) · "+str(elapsed)+" ms total",file=stream)
    return names

def migration_report_names(names):
    if isinstance(names,str):
        raise ValueError("migration names must be a sequence")
    result=tuple(names)
    if any(not isinstance(name,str) or not name.strip() for name in result):
        raise ValueError("invalid migration name")
    return result

def migration_execution_report(names,*,rollback=False,duration_ms=0):
    names=migration_report_names(names)
    if duration_ms<0:
        raise ValueError("invalid duration")
    return {"operation":"rollback" if rollback else "upgrade","migrations":names,"count":len(names),"duration_ms":duration_ms,"status":"success"}

def observe_migration_execution(operation,*,rollback=False,clock):
    start=clock()
    names=operation()
    return migration_execution_report(names,rollback=rollback,duration_ms=max(0,round((clock()-start)*1000)))

def migration_report_duplicate_names(report):
    names=migration_report_names(report["migrations"])
    return tuple(dict.fromkeys(name for i,name in enumerate(names) if name in names[:i]))

def migration_report_expected(report,expected):
    names=migration_report_names(report["migrations"])
    expected=migration_report_names(expected)
    return {"missing":tuple(name for name in dict.fromkeys(expected) if name not in names),"unexpected":tuple(name for name in dict.fromkeys(names) if name not in expected),"order_matches":names==expected}

def migration_report_require_expected(report,expected):
    result=migration_report_expected(report,expected)
    if not result["order_matches"] or migration_report_duplicate_names(report):
        raise ValueError("migration sequence mismatch")
    return report

def migration_report_budget(report,*,maximum_ms):
    if maximum_ms<0:
        raise ValueError("negative budget")
    return {"duration_ms":report["duration_ms"],"maximum_ms":maximum_ms,"within_budget":report["duration_ms"]<=maximum_ms}

def migration_report_json(report):
    import json
    return json.dumps(report,sort_keys=True)

def migration_report_exit_code(report,expected):
    return int(report.get("status")!="success" or not migration_report_expected(report,expected)["order_matches"] or bool(migration_report_duplicate_names(report)))

def migration_report_summary(reports):
    reports=tuple(reports)
    return {"runs":len(reports),"migrations":sum(report["count"] for report in reports),"duration_ms":sum(report["duration_ms"] for report in reports),"rollbacks":sum(report["operation"]=="rollback" for report in reports)}
