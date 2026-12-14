"""Expose safe page metadata as an always-resolved Inertia prop."""
from .inertia_head import HeadInertia,PageHead
from .inertia import always
class NavigationHead(HeadInertia):
    def render(self,request,component,props=None,**kwargs):
        metadata=self.head(request,component)
        if not isinstance(metadata,PageHead):raise TypeError("Expected PageHead")
        metadata.render()
        values=dict(props or {})
        if "pageHead" in values:raise ValueError("Reserved pageHead property")
        values["pageHead"]=always({"title":metadata.title,"description":metadata.description})
        # The parent full-page renderer invokes the callback again; use an
        # immutable request-local adapter instead of mutating shared state.
        adapter=HeadInertia(self.asset_url,self.version,shared=self.shared,
            encrypt_history=self.encrypt_history,ssr=self.ssr,head=lambda req,name:metadata)
        return adapter.render(request,component,values,**kwargs)
