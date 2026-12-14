"""Read bounded index statistics for an explicitly authorized index."""
from .scout import MeiliEngine

def index_health(engine,actor,authorize):
    if not isinstance(engine,MeiliEngine) or not callable(authorize):
        raise TypeError("Engine and authorization policy required")
    if actor is None or authorize(actor,engine.index) is not True:
        raise PermissionError("Index access denied")
    data=engine._call("GET",f"/indexes/{engine.index}/stats")
    count,indexing=data.get("numberOfDocuments"),data.get("isIndexing")
    if type(count) is not int or not 0<=count<2**63 or type(indexing) is not bool:
        raise ValueError("Invalid provider statistics")
    distribution=data.get("fieldDistribution")
    if not isinstance(distribution,dict):
        raise ValueError("Invalid field distribution")
    fields={}
    for field in sorted(engine.fields):
        if field not in distribution:continue
        n=distribution[field]
        if type(n) is not int or not 0<=n<=count:raise ValueError("Invalid field count")
        fields[field]=n
    return {"index":engine.index,"documents":count,"indexing":indexing,"fields":fields}
