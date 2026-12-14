from .inertia import Inertia,SAFE
from starlette.responses import Response
class BoundedInertia(Inertia):
    def __init__(self,*args,max_bytes=1048576,**kwargs):
        if type(max_bytes) is not int or not 1024<=max_bytes<=16777216:raise ValueError("Invalid response budget")
        super().__init__(*args,**kwargs)
        self.max_bytes=max_bytes
    def render(self,*args,**kwargs):
        response=super().render(*args,**kwargs)
        if len(response.body)>self.max_bytes:return Response(status_code=500,headers=SAFE)
        return response
