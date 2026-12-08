from .reactive import NAME
class ActionPolicy:
    def __init__(self,permissions,role_loader):
        if not callable(role_loader):raise TypeError("Role loader required")
        self.permissions={}
        for (component,action),roles in permissions.items():
            if not NAME.fullmatch(component) or not NAME.fullmatch(action):raise ValueError("Invalid component or action")
            self.permissions[(component,action)]=frozenset(roles)
        self.role_loader=role_loader
    def __call__(self,user,component,action):
        allowed=self.permissions.get((component,action),frozenset())
        return bool(allowed.intersection(self.role_loader(user)))
