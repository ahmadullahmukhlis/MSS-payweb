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
