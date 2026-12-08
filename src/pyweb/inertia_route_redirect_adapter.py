from .inertia import local_url
def redirect_named(inertia,request,name,**parameters):
    target=request.app.url_path_for(name,**parameters)
    return inertia.redirect(request,local_url(str(target)))
