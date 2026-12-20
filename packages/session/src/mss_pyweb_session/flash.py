import re
from pyweb.session_flash import SessionFlash

class FlashNamespace:
    def __init__(self,flash,prefix):
        if not isinstance(flash,SessionFlash):raise TypeError("SessionFlash required")
        if not isinstance(prefix,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,30}",prefix):raise ValueError("Invalid flash namespace")
        self.flash,self.prefix=flash,prefix
    def _key(self,name):
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,46}",name):raise ValueError("Invalid flash name")
        return self.prefix+"."+name
    def put(self,request,name,value):return self.flash.put(request,self._key(name),value)
    def peek(self,request,name,default=None):return self.flash.peek(request,self._key(name),default)
    def pull(self,request,name,default=None):return self.flash.pull(request,self._key(name),default)
    def forget(self,request,name):return self.flash.forget(request,self._key(name))
