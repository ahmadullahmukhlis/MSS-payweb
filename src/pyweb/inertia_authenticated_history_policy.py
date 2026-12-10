from .inertia import Inertia
class PrivateInertia(Inertia):
    def __init__(self,*args,**kwargs):
        kwargs["encrypt_history"]=True
        super().__init__(*args,**kwargs)
    def render(self,request,component,props=None,**kwargs):
        kwargs["encrypt_history"]=True
        return super().render(request,component,props,**kwargs)
