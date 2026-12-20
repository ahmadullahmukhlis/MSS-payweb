from pyweb.config_cache import Config

def check_config(config,requirements):
    """Return missing and mistyped keys without exposing configuration values."""
    if not isinstance(config,Config):raise TypeError("Config required")
    allowed=(str,int,float,bool,list,dict,type(None))
    if not isinstance(requirements,dict) or len(requirements)>100 or any(not isinstance(k,str) or not k or len(k)>256 or any(not part for part in k.split(".")) or v not in allowed for k,v in requirements.items()):
        raise ValueError("Invalid configuration contract")
    missing=[];invalid=[]
    for key,expected in requirements.items():
        # Config.get deep-copies its default, so use two different serializable markers.
        a=config.get(key,{"__missing__":1})
        b=config.get(key,{"__missing__":2})
        if a=={"__missing__":1} and b=={"__missing__":2}:missing.append(key)
        elif type(a) is not expected:invalid.append(key)
    return {"ready":not missing and not invalid,"missing":missing,"invalid":invalid}
