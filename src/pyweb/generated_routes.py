"""Route registration for explicitly enabled generated controllers and CRUD modules."""
import importlib.util
import re
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from .database import Model,Query
from .resource_tables import TableContract
from .resource_metadata import resource_metadata
from .resource_relationships import RelationshipField
from .resource_collections import MultiSelectField, RepeaterField
from .resource_file_fields import FileField
from .resource_rich_content import RichTextField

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

def crud_router(db,model,store_schema,update_schema,*,path,current_user,scope,authorize,contract=None,relationships=None,collections=None,rich_fields=None,file_fields=None):
    """Authorized CRUD with an explicit, configurable table field contract."""
    path=_path(path)
    if not isinstance(model,type) or not issubclass(model,Model) or not all(callable(x) for x in (current_user,scope,authorize)):
        raise TypeError("Model, authentication, row scope and policy required")
    contract=contract or TableContract()
    contract.check_model(model,store_schema,update_schema)
    relationships=dict(relationships or {})
    collections=dict(collections or {})
    file_fields=dict(file_fields or {})
    for key,field in file_fields.items():
        if key not in contract.writable or key in relationships or key in collections or not isinstance(field,FileField):
            raise ValueError('File field requires an explicit writable JSON field')
        field.check(model,key)
    rich_fields=dict(rich_fields or {})
    for key,field in rich_fields.items():
        if key not in contract.writable or key in relationships or key in collections or key in file_fields or not isinstance(field,RichTextField):
            raise ValueError('Rich text requires an explicit writable text field')
        field.check(model,key)
    for key,collection in collections.items():
        if key not in contract.writable or key in relationships or not isinstance(collection,(MultiSelectField,RepeaterField)):
            raise ValueError('Collection requires an explicit writable field')
        collection.check(model,key)
    for key, relation in relationships.items():
        if key not in contract.fields or not isinstance(relation,RelationshipField) or dict(contract.filters).get(key)!='integer':
            raise ValueError('Relationship requires an exposed integer filter')
        relation.check(model,key)
    def checked_values(payload,creating,session,user,request,row=None):
        values=contract.values(payload,creating=creating)
        for key,relation in relationships.items():
            if key in values:relation.validate(key,values[key],session,user,request)
        for key,collection in collections.items():
            if key in values:values[key]=collection.validate(key,values[key],session,user,request)
        for key,field in rich_fields.items():
            if key in values:values[key]=field.validate(key,values[key],session,user,request)
        for key,field in file_fields.items():
            if key in values:values[key]=field.validate(key,values[key],user,path+'/'+key,existing=(getattr(row,key) or []) if row is not None else ())
        return values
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
    def view(row):return contract.serialize(row)
    name=path.strip("/").replace("/",".")
    @router.get("",name=name+".index")
    def index(request:Request,user=Depends(current_user),session=Depends(db.dependency)):
        permit(user,"view_any")
        for key,relation in relationships.items():
            raw=request.query_params.get('filter_'+key)
            if raw:relation.validate(key,raw,session,user,request)
        return contract.list(scoped(session,user,request),request.query_params)
    @router.post("",name=name+".store",status_code=201)
    def store(request:Request,payload:store_schema,user=Depends(current_user),session=Depends(db.dependency)):
        permit(user,"create",payload)
        row=model.create(session,**checked_values(payload,True,session,user,request))
        find(session,user,request,row.id)
        return view(row)
    @router.get("/_schema",name=name+".schema")
    def schema(request:Request,response:Response,user=Depends(current_user),session=Depends(db.dependency)):
        permit(user,"view_any")
        response.headers["Cache-Control"]="no-store"
        metadata=resource_metadata(model,contract,store_schema,update_schema)
        for key,relation in relationships.items():
            options=relation.options(session,user,request)
            for column in metadata['columns']:
                if column['key']==key:column.update(filterType='relationship',options=options,lookup=key)
            for field in metadata['createSchema']+metadata['updateSchema']:
                if field['key']==key:field.update(type='select',options=options,lookup=key)
        for field in metadata['createSchema']+metadata['updateSchema']:
            rich=rich_fields.get(field['key'])
            if rich is not None:field.update(rich.metadata())
            upload=file_fields.get(field['key'])
            if upload is not None:field.update(upload.metadata())
            collection=collections.get(field['key'])
            if collection is not None:
                field.update(collection.metadata())
                if isinstance(collection,MultiSelectField):field.update(lookup=field['key'],options=[])
        return metadata
    @router.get("/_options/{field}",name=name+".options")
    def options(field:str,request:Request,response:Response,search:str="",page:int=1,page_size:int=25,selected:int|None=None,user=Depends(current_user),session=Depends(db.dependency)):
        permit(user,"view_any")
        collection=collections.get(field)
        if isinstance(collection,MultiSelectField):
            raw=request.query_params.get('selected_ids','')
            if len(raw)>2100:raise HTTPException(422,'Invalid selected records')
            response.headers['Cache-Control']='no-store'
            return collection.lookup_many(session,user,request,search=search,page=page,size=page_size,selected_ids=raw.split(',') if raw else [])
        relation=relationships.get(field)
        if relation is None:raise HTTPException(404,"Relationship not found")
        response.headers["Cache-Control"]="no-store"
        return relation.lookup(session,user,request,search=search,page=page,size=page_size,selected=selected)
    @router.post("/_files/{field}",name=name+".upload",status_code=201)
    async def upload(field:str,request:Request,user=Depends(current_user)):
        permit(user,"upload",field)
        policy=file_fields.get(field)
        if policy is None:raise HTTPException(404,"File field not found")
        content=bytearray()
        async for chunk in request.stream():
            if len(content)+len(chunk)>policy.max_bytes:raise HTTPException(413,"File exceeds limit")
            content.extend(chunk)
        from starlette.concurrency import run_in_threadpool
        from urllib.parse import unquote
        return await run_in_threadpool(policy.stage,bytes(content),unquote(request.headers.get("x-file-name","")),request.headers.get("content-type","").split(";")[0],user,path+'/'+field)
    @router.get("/{id}/_files/{field}/{index}",name=name+".download")
    def download(id:int,field:str,index:int,request:Request,user=Depends(current_user),session=Depends(db.dependency)):
        if user is None:raise HTTPException(401,"Authentication required")
        row=find(session,user,request,id)
        permit(user,"view",row)
        policy=file_fields.get(field)
        if policy is None:raise HTTPException(404,"File field not found")
        files=getattr(row,field) or []
        if not 0<=index<len(files):raise HTTPException(404,"File not found")
        ref=files[index]
        try:data=policy.storage.get_bounded(ref["key"],max_bytes=policy.max_bytes)
        except FileNotFoundError:raise HTTPException(404,"File not found") from None
        from urllib.parse import quote
        return Response(data,media_type="application/octet-stream",headers={"Content-Disposition":"attachment; filename*=UTF-8''"+quote(ref["name"],safe=""),"X-Content-Type-Options":"nosniff","Cache-Control":"private, no-store","Content-Security-Policy":"sandbox"})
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
        for field,value in checked_values(payload,False,session,user,request,row).items():
            setattr(row,field,value)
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
