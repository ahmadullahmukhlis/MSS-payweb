"""Development server launch summary; never claim readiness before binding."""
import sys
from .cli_presentation import color_enabled, paint
from .cli_tables import clean_cell

def server_url(host, port):
    host={"0.0.0.0":"127.0.0.1","::":"::1"}.get(host,host)
    if ":" in host and not host.startswith("["):
        host=f"[{host}]"
    return f"http://{host}:{port}"

def show_server_start(host, port, *, reload=False, frontend=False, color_mode=None, stream=None):
    stream=sys.stdout if stream is None else stream
    color=color_enabled(stream,color_mode)
    print(paint("MSS PayWeb · Starting server","1;32",color),file=stream)
    print(file=stream)
    print("  Address       "+clean_cell(server_url(host,port) if port else "Assigned by operating system"),file=stream)
    print("  Bind host     "+clean_cell(host),file=stream)
    print("  Auto reload   "+("Enabled" if reload else "Disabled"),file=stream)
    print("  Frontend      "+("Requested (npm dev)" if frontend else "Not requested"),file=stream)
    if host in ("0.0.0.0","::"):
        print(paint("  Warning: listening on all interfaces when startup succeeds.","33",color),file=stream)
    print(file=stream)
    print("  Waiting for server startup. Press Ctrl+C to stop.",file=stream,flush=True)
