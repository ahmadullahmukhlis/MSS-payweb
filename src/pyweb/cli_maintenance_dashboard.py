"""Human-readable maintenance status without changing the marker contract."""
import sys
from .cli_presentation import color_enabled, paint

def show_maintenance(state, *, color_mode=None, stream=None):
    stream=sys.stdout if stream is None else stream
    color=color_enabled(stream,color_mode)
    active=state["active"]
    print(paint("MSS PayWeb · Maintenance status","1;36",color),file=stream)
    print(file=stream)
    print("  Application     "+paint("MAINTENANCE" if active else "AVAILABLE","1;33" if active else "1;32",color),file=stream)
    if active:
        print(f'  Retry after     {state["retry_after"]} seconds',file=stream)
        print("  HTTP requests   503 Service Unavailable",file=stream)
        print("  Resume          pyweb up",file=stream)
    else:
        print("  Maintenance     Disabled",file=stream)
    print(file=stream)
    print("Status reflects the local maintenance marker, not a live server health check.",file=stream)
