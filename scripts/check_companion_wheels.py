"""Validate installed companion versions, imports and completeness against source manifests."""
import importlib
import re
import tomllib
from pathlib import Path
from importlib.metadata import distributions,version

def canonical(name):
    return re.sub(r"[-_.]+","-",name).lower()

def expected_companions(root):
    expected=set()
    for path in sorted((Path(root)/"packages").glob("*/pyproject.toml")):
        project=tomllib.loads(path.read_text(encoding="utf-8"))["project"]
        name=canonical(project["name"])
        if not name.startswith("mss-pyweb-") or name in expected:
            raise ValueError("Invalid or duplicate companion manifest: "+name)
        expected.add(name)
    return expected

def verify(root=None):
    core=version("mss-pyweb")
    checked=set()
    for distribution in distributions():
        name=canonical(distribution.metadata["Name"])
        if not name.startswith("mss-pyweb-"):continue
        if name in checked:raise ValueError("Duplicate installed companion: "+name)
        if distribution.version!=core:raise ValueError("Incompatible companion version: "+name)
        module=importlib.import_module(name.replace("-","_"))
        exports=getattr(module,"__all__",None)
        if (not isinstance(exports,list) or not exports or
                not all(isinstance(s,str) and s.isidentifier() and not s.startswith("_") and hasattr(module,s) for s in exports) or
                len(set(exports))!=len(exports)):
            raise ValueError("Invalid companion import contract: "+name)
        checked.add(name)
    if root is not None:
        expected=expected_companions(root)
        if expected!=checked:
            raise ValueError("Companion inventory mismatch; missing: "+", ".join(sorted(expected-checked))+
                             "; unexpected: "+", ".join(sorted(checked-expected)))
    return sorted(checked)

if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]
    print("Verified installed companions:",", ".join(verify(root)) or "(none declared)")
