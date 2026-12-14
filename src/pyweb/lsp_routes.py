"""Static Python route indexing for editor integrations; never imports project code."""
import ast
import re
from pathlib import Path
from urllib.parse import unquote,urlsplit
METHODS={"get","post","put","patch","delete","options","head","websocket"}

def index(source):
    if not isinstance(source,str) or len(source.encode())>262144:
        raise ValueError("Source limit exceeded")
    try: tree=ast.parse(source)
    except SyntaxError as exc:
        return {"routes":[],"diagnostics":[{"line":max(0,(exc.lineno or 1)-1),
                 "message":"Invalid Python syntax"}]}
    routes=[];diagnostics=[];seen=set()
    for node in ast.walk(tree):
        if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)): continue
        for decorator in node.decorator_list:
            if not isinstance(decorator,ast.Call) or not isinstance(decorator.func,ast.Attribute) or decorator.func.attr not in METHODS or not decorator.args: continue
            arg=decorator.args[0]
            if not isinstance(arg,ast.Constant) or not isinstance(arg.value,str): continue
            path=arg.value
            receiver=ast.unparse(decorator.func.value)
            method=decorator.func.attr.upper()
            key=(receiver,method,path)
            line=decorator.lineno-1
            if not path.startswith("/") or path.startswith("//") or any(ord(c)<32 for c in path):
                diagnostics.append({"line":line,"message":"Route should be a local absolute path"})
                continue
            if key in seen: diagnostics.append({"line":line,"message":"Duplicate literal route on same receiver"})
            seen.add(key)
            routes.append({"method":method,"path":path,"handler":node.name,"line":line})
            if len(routes)>1000: raise ValueError("Route index limit exceeded")
    return {"routes":sorted(routes,key=lambda r:r["line"]),"diagnostics":diagnostics}

class RouteLanguageService:
    """Transport-independent LSP request handlers for trusted editor clients."""
    def __init__(self,root):
        self.root=Path(root).resolve(strict=True)
        self.documents={}

    def _path(self,uri):
        parts=urlsplit(uri)
        if parts.scheme!="file" or parts.netloc not in ("","localhost") or parts.query or parts.fragment:
            raise ValueError("Local file URI required")
        path=Path(unquote(parts.path)).resolve()
        if not path.is_relative_to(self.root) or path.suffix!=".py":
            raise ValueError("File outside Python workspace")
        return path

    def open(self,uri,source):
        path=self._path(uri)
        if path not in self.documents and len(self.documents)>=128: raise ValueError("Document limit exceeded")
        result=index(source)
        self.documents[path]=result
        return [{"range":{"start":{"line":d["line"],"character":0},"end":{"line":d["line"],"character":1}},
                 "severity":2,"source":"pyweb","message":d["message"]} for d in result["diagnostics"]]

    def close(self,uri):
        self.documents.pop(self._path(uri),None)

    def completion(self,prefix=""):
        if not isinstance(prefix,str) or len(prefix)>200: raise ValueError("Invalid prefix")
        candidates={r["path"] for doc in self.documents.values() for r in doc["routes"] if r["path"].startswith(prefix)}
        return [{"label":p,"kind":12,"insertText":p} for p in sorted(candidates)[:100]]
