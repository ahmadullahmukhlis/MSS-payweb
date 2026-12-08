from .inertia import key
def error_bag(errors,*,name=None,max_fields=100):
    if not isinstance(errors,dict) or type(max_fields) is not int or not 1<=max_fields<=1000 or len(errors)>max_fields:raise ValueError("Invalid errors")
    result={}
    for field,message in errors.items():
        if not isinstance(field,str) or not field or len(field)>200 or any(part in ("__proto__","constructor","prototype") for part in field.split(".")):raise ValueError("Invalid field")
        if not isinstance(message,str) or len(message)>1000:raise ValueError("Invalid message")
        result[field]=message
    if name is None:return result
    if not key(name):raise ValueError("Invalid bag")
    return {name:result}
