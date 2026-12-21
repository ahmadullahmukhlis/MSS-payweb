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

    def names(self):
        return tuple(self.profiles)

    def has(self,name):
        return isinstance(name,str) and name in self.profiles

    def guards(self,name):
        return tuple(self.profiles[name])

    def catalog(self):
        return dict(self.profiles)

    def with_profile(self,name,guards):
        return GuardProfiles(self.manager,{**self.profiles,name:guards})

    def without_profile(self,name):
        if name not in self.profiles: raise KeyError(name)
        return GuardProfiles(self.manager,{k:v for k,v in self.profiles.items() if k!=name})

    def merge(self,other):
        if not isinstance(other,GuardProfiles) or other.manager is not self.manager or set(other.profiles)&self.profiles.keys(): raise ValueError('Incompatible profiles')
        return GuardProfiles(self.manager,{**self.profiles,**other.profiles})

    def profiles_for(self,guard):
        if guard not in self.manager.guards: raise KeyError(guard)
        return tuple(name for name,guards in self.profiles.items() if guard in guards)

    def dependency_many(self,names,*,mode='required'):
        if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not self.has(n) for n in names) or len(set(names))!=len(names): raise ValueError('Invalid profile selection')
        return {name:self.dependency(name,mode=mode) for name in names}

    def combined(self,name,*profiles):
        if not profiles or any(not self.has(n) for n in profiles): raise ValueError('Unknown profile')
        guards=tuple(dict.fromkeys(g for n in profiles for g in self.profiles[n]))
        return self.with_profile(name,guards)
