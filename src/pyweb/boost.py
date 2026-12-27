"""Explicit developer context for AI tools; never reads environment or app secrets."""
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
import re
from itertools import islice
from .frontend_route_map_export import frontend_routes

class ProjectContext:
    def __init__(self, root, *, packages=(), documents=()):
        self.root = Path(root).resolve()
        if isinstance(packages,(str,bytes)) or isinstance(documents,(str,bytes)):
            raise ValueError('Expected context inventories')
        self.packages = tuple(islice(packages,65))
        self.documents = tuple(islice(documents,33))
        if len(self.packages) > 64 or len(self.documents) > 32:
            raise ValueError("Context inventory too large")
        if any(not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}", name) for name in self.packages):
            raise ValueError("Invalid distribution name")
        if any(not isinstance(name,str) or not re.fullmatch(r'docs/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*\.md',name) for name in self.documents):
            raise ValueError('Invalid documentation inventory')

        if len(set(self.packages))!=len(self.packages) or len(set(self.documents))!=len(self.documents):
            raise ValueError('Duplicate context inventory')

    def roster(self):
        result = {}
        for name in sorted(set(self.packages)):
            try:
                result[name] = version(name)
            except PackageNotFoundError:
                result[name] = None
        return result

    def docs(self):
        result = {}
        total = 0
        for name in self.documents:
            if not isinstance(name, str) or not re.fullmatch(r"docs/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*\.md", name):
                raise ValueError("Only explicit Markdown documentation is supported")
            target = self.root / name
            current = self.root
            for part in Path(name).parts:
                current = current / part
                if current.is_symlink():
                    raise ValueError("Documentation symlinks are forbidden")
            if not target.is_file():
                raise ValueError("Documentation file unavailable")
            with target.open("rb") as stream:
                raw = stream.read(32769)
            total += len(raw)
            if len(raw) > 32768 or total > 131072:
                raise ValueError("Documentation budget exceeded")
            result[name] = raw.decode("utf-8")
        return result

    def snapshot(self, app, *, route_names=()):
        return {"packages": self.roster(), "routes": frontend_routes(app, names=route_names),
                "documentation": self.docs()}

    def package_names(self):
        return tuple(sorted(set(self.packages)))

    def document_names(self):
        return tuple(self.docs())

    def document_sizes(self):
        return {k:len(v.encode('utf-8')) for k,v in self.docs().items()}

    def document_digests(self):
        import hashlib
        return {k:hashlib.sha256(v.encode('utf-8')).hexdigest() for k,v in self.docs().items()}

    def require_packages(self):
        roster=self.roster()
        if any(v is None for v in roster.values()):raise LookupError('Configured distribution unavailable')
        return roster

    def select_documents(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>32 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names) or not set(names)<=set(self.documents):raise ValueError('Document selection outside allowlist')
        return ProjectContext(self.root,packages=self.packages,documents=names)

    def select_packages(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>64 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names) or not set(names)<=set(self.packages):raise ValueError('Package selection outside allowlist')
        return ProjectContext(self.root,packages=names,documents=self.documents)

    def snapshot_bytes(self,app,*,route_names=(),maximum=262144):
        import json
        if type(maximum) is not int or not 1<=maximum<=1048576:raise ValueError('Invalid context budget')
        from itertools import islice
        if isinstance(route_names,(str,bytes)):raise ValueError('Expected route name sequence')
        names=tuple(islice(route_names,101))
        if len(names)>100:raise ValueError('Too many routes')
        rows={'packages':self.roster(),'routes':frontend_routes(app,names=names) if names else {},'documentation':self.docs()}
        raw=json.dumps(rows,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
        if len(raw)>maximum:raise ValueError('Context exceeds budget')
        return raw

    def snapshot_digest(self,app,**options):
        import hashlib
        return hashlib.sha256(self.snapshot_bytes(app,**options)).hexdigest()

    def context_report(self):
        roster=self.roster();sizes=self.document_sizes()
        return {'packages':len(roster),'missing_packages':tuple(k for k,v in roster.items() if v is None),'documents':len(sizes),'documentation_bytes':sum(sizes.values())}


def context_manifest(context):
    """Return allowlisted metadata without exposing document contents."""
    import hashlib
    if not isinstance(context,ProjectContext):raise TypeError("Expected project context")
    docs=context.docs()
    return {"packages":context.roster(),"documentation":{
        name:{"bytes":len(content.encode("utf-8")),"sha256":hashlib.sha256(content.encode("utf-8")).hexdigest()}
        for name,content in sorted(docs.items())}}

def _checked_manifest(value):
    if not isinstance(value,dict) or set(value)!={"packages","documentation"}:raise ValueError("Invalid context manifest")
    packages,docs=value["packages"],value["documentation"]
    if not isinstance(packages,dict) or len(packages)>64 or not isinstance(docs,dict) or len(docs)>32:raise ValueError("Invalid context manifest size")
    for name,version_value in packages.items():
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}",name) or version_value is not None and (not isinstance(version_value,str) or len(version_value)>256):raise ValueError("Invalid package metadata")
    total=0
    for name,row in docs.items():
        if not isinstance(name,str) or not re.fullmatch(r"docs/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*\.md",name) or not isinstance(row,dict) or set(row)!={"bytes","sha256"} or type(row["bytes"]) is not int or not 0<=row["bytes"]<=32768 or not isinstance(row["sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",row["sha256"]):raise ValueError("Invalid documentation metadata")
        total+=row["bytes"]
    if total>131072:raise ValueError("Documentation budget exceeded")
    return value

def context_manifest_diff(before,after):
    before,after=_checked_manifest(before),_checked_manifest(after)
    result={}
    for key in ("packages","documentation"):
        a,b=before[key],after[key]
        shared=a.keys()&b.keys()
        result[key]={"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),
                     "changed":tuple(sorted(k for k in shared if a[k]!=b[k])),
                     "unchanged":tuple(sorted(k for k in shared if a[k]==b[k]))}
    return result
