from .inertia import Inertia
class ContextInertia(Inertia):
    def render_for(self,request,component,*,principal,project,props=None,**options):
        if not callable(project):raise TypeError("Projection required")
        projected=project(principal)
        if not isinstance(projected,dict):raise TypeError("Projected identity must be a dictionary")
        combined=dict(props or {})
        if "auth" in combined:raise ValueError("Reserved auth prop")
        combined["auth"]={"user":projected}
        return self.render(request,component,combined,**options)
