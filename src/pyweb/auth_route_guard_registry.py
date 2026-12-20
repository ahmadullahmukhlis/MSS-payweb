"""Build explicit route authentication dependencies from registered guards."""
from .auth_guards import AuthManager
class GuardProfiles:
    def __init__(self,manager,profiles):
        if not isinstance(manager,AuthManager) or not isinstance(profiles,dict) or not 1<=len(profiles)<=100:
            raise ValueError("Invalid guard profiles")
        self.manager=manager
        self.profiles={}
        for name,guards in profiles.items():
            if not isinstance(name,str) or not name or not isinstance(guards,(tuple,list)) or not 1<=len(guards)<=10 or any(not isinstance(g,str) or g not in manager.guards for g in guards) or len(set(guards))!=len(guards):
                raise ValueError("Invalid guard profile")
            self.profiles[name]=tuple(guards)
    def dependency(self,profile,*,mode="required"):
        if profile not in self.profiles or mode not in ("required","optional","guest"):
            raise ValueError("Unknown guard profile or mode")
        factory={"required":self.manager.require,"optional":self.manager.optional,"guest":self.manager.guest}[mode]
        return factory(*self.profiles[profile])
