from time import monotonic
def run_probes(probes,*,max_probes=32,clock=monotonic):
    if type(max_probes) is not int or not 1<=max_probes<=100 or not 1<=len(probes)<=max_probes:raise ValueError("Invalid probe count")
    if any(not isinstance(name,str) or not name or not callable(check) for name,check in probes.items()):raise ValueError("Invalid probe")
    results={}
    for name,check in probes.items():
        start=clock()
        try:ready=check() is True
        except Exception:ready=False
        results[name]={"ready":ready,"seconds":max(0,clock()-start)}
    return {"ready":all(row["ready"] for row in results.values()),"probes":results}
