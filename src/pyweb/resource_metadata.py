"""Build public UI metadata from explicitly approved resource fields."""
from sqlalchemy import inspect
from pydantic import BaseModel

def resource_metadata(model,contract,store_schema,update_schema):
    mapper=inspect(model)
    filter_types=dict(contract.filters)
    def form(schema):
        # No defaults, descriptions, internal model metadata or secrets are exposed.
        props=schema.model_json_schema().get("properties",{})
        result=[]
        for key in contract.writable:
            if key not in schema.model_fields:continue
            field=schema.model_fields[key]
            spec=props.get(key,{})
            options=spec.get("anyOf",[])
            if options:spec=next((x for x in options if x.get("type")!="null"),{})
            kind=spec.get("type")
            fmt=spec.get("format")
            control={"integer":"number","number":"number","boolean":"checkbox"}.get(kind,"text")
            if fmt in ("date","email","time","uri"):control={"uri":"url"}.get(fmt,fmt)
            if fmt=="date-time":control="datetime-local"
            item={"key":key,"label":key.replace("_"," ").capitalize(),"type":control,"required":field.is_required() and control!="checkbox"}
            for source,target in (("minLength","minLength"),("maxLength","maxLength"),("minimum","min"),("maximum","max")):
                value=spec.get(source)
                if isinstance(value,(int,float)) and not isinstance(value,bool):item[target]=value
            if control=="number":item["step"]=1 if kind=="integer" else "any"
            if isinstance(spec.get("enum"),list) and all(isinstance(v,str) for v in spec["enum"]):
                item["type"]="select";item["options"]=[{"label":v,"value":v} for v in spec["enum"]]
            if not field.is_required() and field.default_factory is None and isinstance(field.default,(str,int,float,bool)):
                # Only explicitly writable scalar defaults are eligible for the form.
                item["default"]=field.default
            result.append(item)
        return result
    return {"version":1,"columns":[{"key":key,"label":key.replace("_"," ").capitalize(),"sortable":key in contract.sortable or key=="id","filterable":key in filter_types,"filterType":filter_types.get(key)} for key in contract.fields],"createSchema":form(store_schema),"updateSchema":form(update_schema),"searchable":bool(contract.searchable)}
