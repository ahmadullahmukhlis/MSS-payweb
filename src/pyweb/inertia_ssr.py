"""Optional trusted local Node renderer; no network SSR endpoint."""
import json
from pathlib import Path
import shutil
import subprocess
from markupsafe import Markup


class NodeRenderer:
    def __init__(self, script, *, timeout=3):
        self.script=Path(script).resolve(strict=True)
        if not self.script.is_file() or self.script.suffix not in ('.mjs','.cjs','.js') or type(timeout) is not int or not 1<=timeout<=10:
            raise ValueError('Invalid SSR renderer configuration')
        self.node=shutil.which('node')
        if not self.node:raise ValueError('Node.js is required for SSR')
        self.timeout=timeout

    def __call__(self,page):
        data=json.dumps(page,ensure_ascii=True,allow_nan=False).encode()
        if len(data)>1048576:raise ValueError('SSR input too large')
        result=subprocess.run([self.node,str(self.script)],input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              cwd=self.script.parent,timeout=self.timeout,check=True)
        if len(result.stdout)>1048576:raise ValueError('SSR output too large')
        return Markup(result.stdout.decode('utf-8'))
