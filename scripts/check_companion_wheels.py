"""Check each installed companion's version and declared public symbols."""
import importlib
from importlib.metadata import distributions,version
def verify():
    core=version("mss-pyweb")
    checked=[]
    for distribution in distributions():
        name=distribution.metadata["Name"]
        if not name.lower().startswith("mss-pyweb-"):continue
        if distribution.version!=core:raise ValueError("Incompatible companion version: "+name)
        module=importlib.import_module(name.replace("-","_").lower())
        exports=getattr(module,"__all__",None)
        if not isinstance(exports,list) or not exports or not all(hasattr(module,symbol) for symbol in exports):
            raise ValueError("Invalid companion import contract: "+name)
        checked.append(name)
    return sorted(checked)
if __name__=="__main__":
    print("Verified installed companions:",", ".join(verify()) or "(none present on this branch)")
