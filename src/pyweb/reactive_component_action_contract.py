from .reactive import Components
class ComponentContracts:
    def __init__(self,components,requirements):
        if not isinstance(components,Components):raise TypeError("Components required")
        self.components=components
        self.requirements={name:frozenset(actions) for name,actions in requirements.items()}
    def missing(self):
        result={}
        for name,actions in self.requirements.items():
            row=self.components.components.get(name)
            if row is None:result[name]=None
            else:
                absent=actions-set(row[2])
                if absent:result[name]=sorted(absent)
        return result
    def require_complete(self):
        if self.missing():raise RuntimeError("Incomplete reactive component contract")

def component_names(components):
    if not isinstance(components,Components): raise TypeError("Expected components")
    return tuple(components.components)

def component_actions(components,name):
    component_names(components)
    return tuple(components.components[name][2])

def component_action_schema(components,name,action):
    component_names(components)
    return components.components[name][2][action][0]

def component_action_fields(components,name,action):
    return tuple(component_action_schema(components,name,action).model_fields)

def component_action_validate(components,name,action,payload):
    import json
    if not isinstance(payload,dict) or len(json.dumps(payload,allow_nan=False,ensure_ascii=False).encode())>components.max_data_bytes: raise ValueError("Invalid payload")
    return component_action_schema(components,name,action).model_validate(payload,strict=True)

def component_action_document(components,name):
    return {a:component_action_schema(components,name,a).model_json_schema() for a in component_actions(components,name)}

def component_contract_inventory(components):
    return {n:component_actions(components,n) for n in component_names(components)}

def component_contract_report(components,requirements):
    if not isinstance(requirements,dict) or len(requirements)>100 or any(not isinstance(v,(list,tuple)) or len(v)>100 for v in requirements.values()): raise ValueError("Invalid contract")
    missing=ComponentContracts(components,requirements).missing()
    return {"ready":not missing,"missing":missing,"inventory":component_contract_inventory(components)}

def component_contract_diff(before,after):
    a,b=map(component_contract_inventory,(before,after))
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"actions":{k:{"added":tuple(v for v in b[k] if v not in a[k]),"removed":tuple(v for v in a[k] if v not in b[k])} for k in a.keys()&b.keys() if a[k]!=b[k]}}

def component_require_action(components,name,action,*,actor):
    from .orm_tools import sync_call
    if actor is None or sync_call(components.authorize,actor,name) is not True or components.authorize_action is None or sync_call(components.authorize_action,actor,name,action) is not True: raise PermissionError("Action denied")
    return component_action_schema(components,name,action)
