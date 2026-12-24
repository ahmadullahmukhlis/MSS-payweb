"""Selected top-level nested groups using the existing preview HTTP protocol."""
from .precognition import LiveForm, NAME
from .nested_validation import Object, NestedValidator
from .validation import ValidationError

class NestedLiveForm(LiveForm):
    def __init__(self, schema, *, max_nodes=5000, max_errors=100):
        if not isinstance(schema, Object) or not 1 <= len(schema.fields) <= 100:
            raise ValueError("Expected bounded root object")
        self.schema = dict(schema.fields)
        if any(not isinstance(key,str) or not NAME.fullmatch(key) for key in self.schema):
            raise ValueError("Invalid nested form field")
        self.validator = NestedValidator(schema,max_nodes=max_nodes,max_errors=max_errors)
        self.max_nodes, self.max_errors = max_nodes,max_errors

    def preview(self, data, fields):
        if not isinstance(data,dict) or set(data)-self.schema.keys():
            raise ValidationError({"_payload":["Unexpected form data."]})
        if not fields or len(fields)>len(self.schema) or len(set(fields))!=len(fields) or any(key not in self.schema for key in fields):
            raise ValueError("Invalid preview field selection")
        selected = {key:self.schema[key] for key in fields}
        validator = NestedValidator(Object(selected),max_nodes=self.max_nodes,max_errors=self.max_errors)
        validator.validate({key:data[key] for key in fields if key in data})



class ObjectPathLiveForm(NestedLiveForm):
    """Opt-in dotted object field previews; arrays are validated as whole groups.

    Submitted unselected siblings are ignored. Unknown fields at projected
    object levels are rejected. Final validation always uses the full schema.
    """
    def __init__(self,schema,**options):
        super().__init__(schema,**options)
        self._paths={}
        def walk(node,path):
            if path:self._paths[path]=node
            if node[0]=="object":
                for key,child in node[3][0].items():
                    walk(child,path+"."+key if path else key)
        walk(self.validator.schema,"")
        if len(self._paths)>10000:raise ValueError("Preview path inventory exceeded")

    def valid_selection(self,fields):
        if (not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=100
                or any(not isinstance(key,str) or key not in self._paths for key in fields)
                or len(set(fields))!=len(fields)):
            return False
        chosen=set(fields)
        for path in chosen:
            parts=path.split(".")
            if any(".".join(parts[:i]) in chosen for i in range(1,len(parts))):
                return False
        return True

    def preview(self,data,fields):
        if not isinstance(data,dict) or set(data)-self.schema.keys():
            raise ValidationError({"_payload":["Unexpected form data."]})
        if not self.valid_selection(fields):
            raise ValueError("Invalid preview field selection")
        chosen=set(fields)
        def project(node,value,path):
            if path in chosen:return node,value
            kind,required,nullable,config=node
            children,reject_unknown=config
            projected={}
            if isinstance(value,dict) and reject_unknown and set(value)-children.keys():
                raise ValidationError({path or "_payload":["Unknown fields are not allowed."]})
            output={} if isinstance(value,dict) else value
            for name,child in children.items():
                child_path=path+"."+name if path else name
                if not any(p==child_path or p.startswith(child_path+".") for p in chosen):
                    continue
                child_node,child_value=project(child,value.get(name,_ABSENT) if isinstance(value,dict) else _ABSENT,child_path)
                projected[name]=child_node
                if isinstance(output,dict) and child_value is not _ABSENT:output[name]=child_value
            return (kind,required,nullable,(projected,reject_unknown)),output
        schema,values=project(self.validator.schema,data,"")
        # Reuse the compiled rule objects; do not re-consume rule generators.
        import copy
        validator=copy.copy(self.validator)
        validator.schema=schema
        validator.validate(values)


_ABSENT=object()
