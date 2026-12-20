from pyweb.blade_views import ComponentViews

def render_view(views,name,*,context=None,status=200):
    if not isinstance(views,ComponentViews):raise TypeError("ComponentViews required")
    if type(status) is not int or status not in (200,201,400,403,404,422,500):raise ValueError("Invalid view status")
    if context is None:context={}
    if not isinstance(context,dict) or len(context)>128 or any(not isinstance(k,str) or not k.isidentifier() or k=="name" for k in context):raise ValueError("Invalid view context")
    response=views.render(name,**context)
    response.status_code=status
    response.headers["X-Content-Type-Options"]="nosniff"
    return response
