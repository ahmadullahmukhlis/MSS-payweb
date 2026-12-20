from itertools import islice
from pyweb.validation import Validator,ValidationError

class BatchValidationError(ValueError):
    def __init__(self,errors):
        self.errors=errors
        super().__init__("Batch validation failed")

def validate_batch(validator,rows,*,maximum=100):
    if not isinstance(validator,Validator):raise TypeError("Validator required")
    if type(maximum) is not int or not 1<=maximum<=1000 or isinstance(rows,(str,bytes,dict)):
        raise ValueError("Invalid batch policy")
    values=list(islice(rows,maximum+1))
    if len(values)>maximum:raise ValueError("Batch limit exceeded")
    result=[];errors={}
    for i,row in enumerate(values):
        try:result.append(validator.validate(row))
        except ValidationError as exc:errors[i]={field:list(messages) for field,messages in exc.errors.items()}
    if errors:raise BatchValidationError(errors)
    return result
