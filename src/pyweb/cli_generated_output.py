"""Consistent, terminal-safe generator success summaries."""
import json
import sys
from pathlib import Path
from .cli_presentation import color_enabled, paint
from .cli_tables import clean_cell

def show_generated(paths, *, as_json=False, color_mode=None, stream=None):
    stream=sys.stdout if stream is None else stream
    names=[Path(path).as_posix() for path in paths]
    if as_json:
        print(json.dumps({"created":names,"count":len(names)},ensure_ascii=False),file=stream)
        return
    color=color_enabled(stream,color_mode)
    print(paint("Code generation","1;32",color),file=stream)
    print(file=stream)
    for name in names:
        print("  "+paint("CREATED","1;32",color)+"  "+clean_cell(name),file=stream)
    print(file=stream)
    print(f"Successfully created {len(names)} file(s)." if names else "No files created.",file=stream)
