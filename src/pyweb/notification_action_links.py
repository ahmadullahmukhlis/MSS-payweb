from urllib.parse import urlsplit
from dataclasses import dataclass

@dataclass(frozen=True)
class NotificationAction:
    label: str
    url: str
    def __post_init__(self):
        if not isinstance(self.label,str) or not self.label.strip() or len(self.label)>128 or any(ord(c)<32 or ord(c)==127 for c in self.label):
            raise ValueError("Invalid action label")
        if not isinstance(self.url,str) or len(self.url)>2048 or any(c.isspace() or ord(c)<32 or ord(c)==127 or c in '<>"\\' for c in self.url):
            raise ValueError("Invalid action URL")
        parsed=urlsplit(self.url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username is not None or parsed.password is not None:
            raise ValueError("Expected HTTPS action URL")
    def as_dict(self):
        return {"label":self.label,"url":self.url}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={"label","url"}: raise ValueError("Invalid action")
        return cls(value["label"],value["url"])

    def with_label(self,label):
        return NotificationAction(label,self.url)

    def origin(self):
        from .http_forwarded_port import canonical_origin
        p=urlsplit(self.url)
        return canonical_origin(p.scheme+"://"+p.netloc)

    def require_origin(self,origins):
        from .http_forwarded_port import origin_require
        origin_require(self.origin(),origins)
        return self

def action_inventory(actions,*,maximum=10):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100: raise ValueError("Invalid action budget")
    rows=tuple(islice(actions,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,NotificationAction) for v in rows): raise ValueError("Invalid action inventory")
    if len({r.label for r in rows})!=len(rows): raise ValueError("Duplicate action label")
    return rows

def action_documents(actions,*,maximum=10):
    return tuple(v.as_dict() for v in action_inventory(actions,maximum=maximum))

def action_from_documents(rows,*,maximum=10):
    return action_inventory((NotificationAction.from_dict(v) for v in rows),maximum=maximum)

def action_for_label(actions,label,*,maximum=10):
    return next((v for v in action_inventory(actions,maximum=maximum) if v.label==label),None)

def action_trusted_inventory(actions,origins,*,maximum=10):
    from .http_forwarded_port import origin_inventory
    origins=origin_inventory(origins)
    return tuple(v.require_origin(origins) for v in action_inventory(actions,maximum=maximum))

def action_payload(payload,actions,origins,*,maximum=10):
    if not isinstance(payload,dict) or "actions" in payload: raise ValueError("Invalid payload")
    rows=action_trusted_inventory(actions,origins,maximum=maximum)
    return {**payload,"actions":list(action_documents(rows,maximum=maximum))}

def action_query_keys(action):
    from urllib.parse import parse_qsl
    if not isinstance(action,NotificationAction):raise TypeError("Expected action")
    return tuple(k for k,_ in parse_qsl(urlsplit(action.url).query,keep_blank_values=True,max_num_fields=100))

def action_path_policy(paths):
    if not isinstance(paths,(list,tuple)) or not 1<=len(paths)<=100:raise ValueError("Invalid paths")
    if any(not isinstance(p,str) or not p.startswith("/") or p.startswith("//") or "%" in p or "?" in p or "#" in p or "\\" in p or any(c in (".","..") for c in p.split("/")) for p in paths):raise ValueError("Invalid path")
    return tuple(dict.fromkeys(paths))

def action_require_path(action,paths):
    from urllib.parse import unquote
    path=urlsplit(action.url).path or "/"
    if "%" in path or unquote(path)!=path or any(v in (".","..") for v in path.split("/")) or path not in action_path_policy(paths):raise PermissionError("Action path denied")
    return action

def action_require_query(action,allowed):
    if not isinstance(allowed,(tuple,list)) or len(allowed)>100 or any(not isinstance(v,str) or not v for v in allowed):raise ValueError("Invalid allowed query")
    keys=action_query_keys(action)
    if len(set(keys))!=len(keys) or not set(keys)<=set(allowed):raise PermissionError("Action query denied")
    return action

def action_require_no_fragment(action):
    if urlsplit(action.url).fragment:raise PermissionError("Action fragment denied")
    return action

def action_route_admit(action,origins,paths,query_keys):
    return action_require_no_fragment(action_require_query(action_require_path(action.require_origin(origins),paths),query_keys))

def action_route_inventory(actions,origins,paths,query_keys,*,maximum=10):
    return tuple(action_route_admit(v,origins,paths,query_keys) for v in action_inventory(actions,maximum=maximum))

def action_route_payload(payload,actions,origins,paths,query_keys,*,maximum=10):
    rows=action_route_inventory(actions,origins,paths,query_keys,maximum=maximum)
    return action_payload(payload,rows,origins,maximum=maximum)

def action_route_report(actions,origins,paths,query_keys):
    rows=action_route_inventory(actions,origins,paths,query_keys)
    return {"count":len(rows),"paths":tuple(urlsplit(v.url).path or "/" for v in rows),"query_keys":tuple(action_query_keys(v) for v in rows)}

def action_route_authorized(actions,origins,paths,query_keys,*,actor,authorize):
    from .orm_tools import sync_call
    rows=action_route_inventory(actions,origins,paths,query_keys)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,v.label,v.url) is not True for v in rows):raise PermissionError("Action denied")
    return rows


def action_path(action):
    if not isinstance(action,NotificationAction): raise ValueError('Invalid action')
    return urlsplit(action.url).path or '/'

def action_require_path_prefix(action,prefixes):
    from urllib.parse import unquote
    if not isinstance(prefixes,(list,tuple)) or not prefixes or len(prefixes)>100 or any(not isinstance(p,str) or not p.startswith('/') or p.endswith('/') and p!='/' for p in prefixes): raise ValueError('Invalid path policy')
    path=action_path(action)
    decoded=unquote(path)
    if decoded!=path or any(s in ('.','..') for s in path.split('/')) or '\\' in path or '//' in path: raise ValueError('Ambiguous path')
    if not any(p=='/' or path==p or path.startswith(p+'/') for p in prefixes): raise PermissionError('Action path denied')
    return action

def action_require_fragment_free(action):
    if urlsplit(action.url).fragment: raise ValueError('Action fragment denied')
    return action

def action_checked_query_keys(action):
    from urllib.parse import parse_qsl
    return tuple(k for k,v in parse_qsl(urlsplit(action.url).query,keep_blank_values=True,max_num_fields=100))

def action_require_query_keys(action,allowed):
    if not isinstance(allowed,(tuple,list)) or len(allowed)>100 or any(not isinstance(k,str) for k in allowed): raise ValueError('Invalid query policy')
    keys=action_checked_query_keys(action)
    if len(set(keys))!=len(keys) or not set(keys)<=set(allowed): raise PermissionError('Action query denied')
    return action

def action_checked_inventory(actions,origins,*,prefixes,query_keys=(),maximum=10):
    rows=action_trusted_inventory(actions,origins,maximum=maximum)
    return tuple(action_require_query_keys(action_require_fragment_free(action_require_path_prefix(v,prefixes)),query_keys) for v in rows)

def action_checked_payload(payload,actions,origins,**policy):
    if not isinstance(payload,dict) or 'actions' in payload: raise ValueError('Invalid payload')
    rows=action_checked_inventory(actions,origins,**policy)
    return {**payload,'actions':[v.as_dict() for v in rows]}

def action_relabel_inventory(actions,labels,*,maximum=10):
    rows=action_inventory(actions,maximum=maximum)
    if not isinstance(labels,dict) or not labels.keys()<={v.label for v in rows}: raise ValueError('Unknown labels')
    return action_inventory((v.with_label(labels.get(v.label,v.label)) for v in rows),maximum=maximum)

def action_origin_groups(actions,*,maximum=10):
    groups={}
    for action in action_inventory(actions,maximum=maximum): groups.setdefault(action.origin(),[]).append(action.label)
    return {k:tuple(v) for k,v in groups.items()}

def action_require_unique_urls(actions,*,maximum=10):
    rows=action_inventory(actions,maximum=maximum)
    if len({v.url for v in rows})!=len(rows): raise ValueError('Duplicate URL')
    return rows
