from pyweb.auth_guards import AuthManager

def require_guards(manager,names):
    """Validate the complete explicit guard selection before building a dependency."""
    if not isinstance(manager,AuthManager):raise TypeError("AuthManager required")
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=16 or any(not isinstance(n,str) or n not in manager.guards for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid guard selection")
    return manager.require(*names)
