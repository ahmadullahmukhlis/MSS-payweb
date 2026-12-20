"""Database health presentation using only the existing safe health report."""
import sys
from .cli_presentation import color_enabled, paint
from .cli_tables import clean_cell

def show_database_health(report, *, color_mode=None, stream=None):
    stream=sys.stdout if stream is None else stream
    color=color_enabled(stream,color_mode)
    connection=report["connection"]
    elapsed=connection["elapsed_ms"]
    sections={
        "Connection":{
            "Dialect":report["dialect"],
            "Driver":report["driver"],
            "Status":"Connected" if connection["ok"] else "Unavailable",
            "Latency":f"{elapsed:.2f} ms" if elapsed is not None else "Unavailable",
        },
        "Connection pool":report["pool"],
        "Database features":{key:"Supported" if value else "Not supported" for key,value in report["features"].items()},
    }
    print(paint("MSS PayWeb · Database diagnostics","1;32",color),file=stream)
    for title,values in sections.items():
        print(file=stream)
        print(paint(title,"1;33",color),file=stream)
        width=max(map(len,values),default=0)+3
        for key,value in values.items():
            label=clean_cell(value)
            if title=="Connection" and key=="Status":
                label=paint(label,"32" if connection["ok"] else "31",color)
            print("  "+clean_cell(key).ljust(width)+label,file=stream)
    return 0 if connection["ok"] else 1
