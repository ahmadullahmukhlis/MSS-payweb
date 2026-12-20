"""Parse a canonical component revision tag before compare-and-swap actions."""
import re
from fastapi import HTTPException
from .reactive_component_state_revision import require_revision

def revision_tag(revision):
    if type(revision) is not int or not 0<=revision<2**63-1:
        raise ValueError("Invalid component revision")
    return '"rev-'+str(revision)+'"'

def require_revision_header(values,actual):
    if not isinstance(values,(list,tuple)) or not values:
        raise HTTPException(428,"Component revision required")
    if len(values)!=1 or not isinstance(values[0],str) or len(values[0])>25:
        raise HTTPException(400,"Invalid component revision header")
    match=re.fullmatch(r'"rev-(0|[1-9][0-9]{0,18})"',values[0])
    if not match or int(match.group(1))>=2**63-1:
        raise HTTPException(400,"Invalid component revision header")
    if type(actual) is not int or not 0<=actual<2**63-1:
        raise HTTPException(422,"Invalid revision")
    return require_revision(int(match.group(1)),actual)
