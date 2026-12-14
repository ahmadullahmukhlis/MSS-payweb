"""Configure only fields allowed by the trusted Scout index definition."""
from .scout import MeiliEngine,_key

def configure_index(engine,actor,authorize,*,searchable,filterable=(),sortable=()):
    if not isinstance(engine,MeiliEngine) or not callable(authorize):
        raise TypeError("Search engine and settings policy required")
    settings={}
    for key,values in (("searchableAttributes",searchable),("filterableAttributes",filterable),("sortableAttributes",sortable)):
        if not isinstance(values,(list,tuple)) or len(values)>64:
            raise ValueError("Invalid index field list")
        fields=[_key(v) for v in values]
        if len(set(fields))!=len(fields) or not set(fields)<=engine.fields:
            raise ValueError("Unexpected or duplicate index field")
        settings[key]=fields
    if not settings["searchableAttributes"]:
        raise ValueError("At least one explicit searchable field is required")
    if actor is None or authorize(actor,engine.index,settings) is not True:
        raise PermissionError("Index settings denied")
    return engine._task(engine._call("PATCH",f"/indexes/{engine.index}/settings",json=settings))
