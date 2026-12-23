"""Route registration for explicitly enabled generated controllers and CRUD modules."""
import importlib.util
import re
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from .database import Model,Query

def _path(path):
    if not isinstance(path,str) or not re.fullmatch(r"/[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*",path):
        raise ValueError("Expected static resource path")
    return path

def register_controller(router,controller,*,path,mode,current_user):
    path=_path(path)
    if not callable(current_user):raise TypeError("Authentication required")
    def authenticated(user=Depends(current_user)):
        if user is None:raise HTTPException(401,"Authentication required")
        return user
    member="/{id}"
    actions={
        "resource":[("index","GET",""),("create","GET","/create"),("store","POST",""),("show","GET",member),("edit","GET",member+"/edit"),("update","PUT",member),("destroy","DELETE",member)],
        "api":[("index","GET",""),("store","POST",""),("show","GET",member),("update","PUT",member),("destroy","DELETE",member)],
        "singleton":[("show","GET",""),("edit","GET","/edit"),("update","PUT","")],
        "invokable":[("__call__","GET","")],
    }
    if mode not in actions:raise ValueError("Unknown controller style")
    selected=[(action,method,suffix,getattr(controller,action,None)) for action,method,suffix in actions[mode]]
    if any(not callable(handler) for _,_,_,handler in selected):raise ValueError("Incomplete controller")
    for action,method,suffix,handler in selected:
        router.add_api_route(path+suffix,handler,methods=[method],name=path.strip("/").replace("/",".")+"."+action,dependencies=[Depends(authenticated)])
    return router

def crud_router(db,model,store_schema,update_schema,*,path,current_user,scope,authorize):
    """Explicitly authorized CRUD for the generated integer-ID/name model."""
    path=_path(path)
    if not isinstance(model,type) or not issubclass(model,Model) or not all(callable(x) for x in (current_user,scope,authorize)):
        raise TypeError("Model, authentication, row scope and policy required")
    router=APIRouter(prefix=path)
    def permit(user,action,resource=None):
        if user is None:raise HTTPException(401,"Authentication required")
        if authorize(user,action,resource) is not True:raise HTTPException(403,"Access denied")
    def scoped(session,user,request):
        query=scope(model.query(session),user,request)
        if not isinstance(query,Query) or query.model is not model or query.session is not session:
            raise TypeError("Expected scoped query for this model and session")
        return query
    def find(session,user,request,identity):
        row=scoped(session,user,request).where_key(identity).first()
        if row is None:raise HTTPException(404,"Resource not found")
        return row
    def view(row):return {"id":row.id,"name":row.name}
    name=path.strip("/").replace("/",".")
    @router.get("",name=name+".index")
    def index(request:Request,user=Depends(current_user),session=Depends(db.dependency)):
        permit(user,"view_any")
        params=request.query_params
        allowed={"page","page_size","search","sort","direction","filter_name","filter_id"}
        if any(key not in allowed or len(params.getlist(key))!=1 for key in params):
            raise HTTPException(422,"Invalid table query parameters")
        try:
            page=int(params.get("page","1"))
            size=int(params.get("page_size","100"))
            if not 1<=page<=1000000 or not 1<=size<=100:raise ValueError()
        except ValueError:
            raise HTTPException(422,"Invalid pagination")
        sort=params.get("sort") or "id"
        direction=params.get("direction","asc")
        if sort not in {"id","name"} or direction not in {"asc","desc"}:
            raise HTTPException(422,"Invalid sort")
        search=params.get("search","")
        name_filter=params.get("filter_name","")
        if len(search)>256 or len(name_filter)>256:
            raise HTTPException(422,"Filter exceeds 256 characters")
        query=scoped(session,user,request)
        if search:query=query.where_contains("name",search,insensitive=True)
        if name_filter:query=query.where_contains("name",name_filter,insensitive=True)
        if "filter_id" in params:
            try:
                identity=int(params["filter_id"])
                if not 1<=identity<2**63:raise ValueError()
            except ValueError:
                raise HTTPException(422,"Invalid ID filter")
            query=query.where("id",identity)
        query=query.reorder(sort,descending=direction=="desc")
        if sort!="id":query=query.order_by("id")
        result=query.page(page,size)
        return {"data":[view(row) for row in result["data"]],"total":result["total"],
                "page":page,"page_size":size,"last_page":result["last_page"]}
    @router.post("",name=name+".store",status_code=201)
    def store(request:Request,payload:store_schema,user=Depends(current_user),session=Depends(db.dependency)):
        permit(user,"create",payload)
        row=model.create(session,name=payload.name)
        find(session,user,request,row.id)
        return view(row)
    @router.get("/{id}",name=name+".show")
    def show(id:int,request:Request,user=Depends(current_user),session=Depends(db.dependency)):
        if user is None:raise HTTPException(401,"Authentication required")
        row=find(session,user,request,id)
        permit(user,"view",row)
        return view(row)
    @router.put("/{id}",name=name+".update")
    @router.patch("/{id}",name=name+".partial_update")
    def update(id:int,request:Request,payload:update_schema,user=Depends(current_user),session=Depends(db.dependency)):
        if user is None:raise HTTPException(401,"Authentication required")
        row=find(session,user,request,id)
        permit(user,"update",row)
        row.name=payload.name
        session.flush()
        find(session,user,request,id)
        return view(row)
    @router.delete("/{id}",name=name+".destroy",status_code=204,response_class=Response)
    def destroy(id:int,request:Request,user=Depends(current_user),session=Depends(db.dependency)):
        if user is None:raise HTTPException(401,"Authentication required")
        row=find(session,user,request,id)
        permit(user,"delete",row)
        session.delete(row)
        session.flush()
        return Response(status_code=204)
    return router

def mount_generated_routes(router,*,configurations,root="routes/generated"):
    """Mount explicitly configured generated modules; never scan or enable untrusted code."""
    if not isinstance(configurations,dict) or len(configurations)>1000:raise ValueError("Invalid route configuration")
    if not configurations:return router
    root=Path(root).resolve(strict=True)
    prepared=[]
    for name,options in configurations.items():
        if not isinstance(name,str) or not name.isascii() or not name.isidentifier() or not isinstance(options,dict):
            raise ValueError("Invalid generated route configuration")
        path=root/(name+".py")
        if path.is_symlink() or not path.is_file():raise ValueError("Missing trusted route module")
        spec=importlib.util.spec_from_file_location("_pyweb_generated_"+name,path)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        prepared.append((module.register,options))
    pending=APIRouter()
    for register,options in prepared:register(pending,**options)
    router.include_router(pending)
    return router
