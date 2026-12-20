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
