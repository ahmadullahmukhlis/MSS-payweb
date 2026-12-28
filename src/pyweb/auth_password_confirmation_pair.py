"""Validate enrollment/reset form pairs without normalizing passwords."""
import hmac
from collections.abc import Mapping
from .auth_password_input_policy import PasswordPolicy

def _fields(*names):
    if any(not isinstance(name,str) or not name.isidentifier() or len(name)>128 for name in names) or len(set(names))!=len(names):
        raise ValueError("Invalid credential fields")
    return names

def _snapshot(data):
    if not isinstance(data,Mapping) or len(data)>100:raise ValueError("Invalid credential form")
    return dict(data)

def _current_value(value):
    if not isinstance(value,str) or not 1<=len(value)<=4096:raise ValueError("Current password required")
    try:encoded=value.encode("utf-8")
    except UnicodeError:raise ValueError("Invalid current password") from None
    if len(encoded)>4096:raise ValueError("Invalid current password")
    return encoded
def confirm_password(password,confirmation,*,policy=None,blocklist=None):
    policy=PasswordPolicy() if policy is None else policy
    if not isinstance(policy,PasswordPolicy) or (blocklist is not None and not callable(blocklist)):
        raise ValueError("Invalid password policy")
    if not isinstance(password,str) or not isinstance(confirmation,str) or len(password)>policy.max_bytes or len(confirmation)>policy.max_bytes:
        raise ValueError("Invalid password pair")
    try: left,right=password.encode("utf-8"),confirmation.encode("utf-8")
    except UnicodeError: raise ValueError("Invalid password encoding") from None
    if len(left)>policy.max_bytes or len(right)>policy.max_bytes:
        raise ValueError("Password pair too long")
    if not hmac.compare_digest(left,right):
        raise ValueError("Password confirmation mismatch")
    return policy.validate(password,blocklist=blocklist)


def password_pair_from_form(data,*,field='password',confirmation_field='password_confirmation',policy=None,blocklist=None):
    _fields(field,confirmation_field)
    data=_snapshot(data)
    if field not in data or confirmation_field not in data:raise ValueError("Invalid password form")
    return confirm_password(data[field],data[confirmation_field],policy=policy,blocklist=blocklist)


def password_pair_matches(password,confirmation,*,policy=None):
    try: confirm_password(password,confirmation,policy=policy)
    except (ValueError,TypeError): return False
    return True


def password_form_errors(data,**options):
    try: password_pair_from_form(data,**options)
    except (ValueError,TypeError): return {'password':'Invalid password or confirmation'}
    return {}


def password_form_without_secrets(data,*,field='password',confirmation_field='password_confirmation'):
    from collections.abc import Mapping
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return {k:v for k,v in data.items() if k not in (field,confirmation_field)}


def password_pair_hash(data,hasher,**options):
    from .orm_tools import sync_call
    if not callable(hasher): raise TypeError('Expected password hasher')
    result=sync_call(hasher,password_pair_from_form(data,**options))
    if not isinstance(result,str) or not result: raise ValueError('Invalid password hash')
    return result


def password_change_form(data,verify_current,*,current_field='current_password',**options):
    from .orm_tools import sync_call
    _fields(current_field,options.get("field","password"),options.get("confirmation_field","password_confirmation"))
    if not callable(verify_current):raise TypeError("Expected credential verifier")
    data=_snapshot(data)
    current=data.get(current_field);encoded=_current_value(current)
    if sync_call(verify_current,current) is not True:raise PermissionError("Password change denied")
    password=password_pair_from_form(data,**options)
    if hmac.compare_digest(encoded,password.encode("utf-8")):raise ValueError("Password must change")
    return password


def password_pair_rule(**options):
    return lambda data:not password_form_errors(data,**options)


def password_reset_apply(data,consume,hasher,*,token_field='token',**options):
    return password_reset_checked(data,consume,hasher,token_field=token_field,**options)


def password_change_apply(data,verify_current,hasher,save,**options):
    from .orm_tools import sync_call
    if not callable(save) or not callable(hasher): raise TypeError('Expected callbacks')
    password=password_change_form(data,verify_current,**options);encoded=sync_call(hasher,password)
    if not isinstance(encoded,str) or not encoded: raise ValueError('Invalid hash')
    if sync_call(save,encoded) is not True: raise RuntimeError('Password update rejected')
    return True


def password_confirmation_dependency(*,policy=None,blocklist=None):
    from fastapi import Body,HTTPException
    def dependency(data:dict=Body(...)):
        try: return password_pair_from_form(data,policy=policy,blocklist=blocklist)
        except (ValueError,TypeError): raise HTTPException(422,'Invalid password or confirmation',headers={'Cache-Control':'no-store'}) from None
    return dependency

def password_form_fields(field="password",confirmation_field="password_confirmation",current_field="current_password",token_field="token"):
    return _fields(field,confirmation_field,current_field,token_field)

def password_redacted_form(data,**fields):
    from collections.abc import Mapping
    if not isinstance(data,Mapping):raise ValueError("Invalid form")
    return {k:v for k,v in data.items() if k not in password_form_fields(**fields)}

def password_form_validate_keys(data,*,allowed=()):
    from collections.abc import Mapping
    data=_snapshot(data)
    if not isinstance(allowed,(tuple,list)) or len(allowed)>100:raise ValueError("Unexpected form field")
    _fields(*allowed)
    if not set(data)<=set((*password_form_fields(),*allowed)):raise ValueError("Unexpected form field")
    return data

def password_change_verified(data,stored,verify,**options):
    from .orm_tools import sync_call
    if not isinstance(stored,str) or not stored or not callable(verify):raise ValueError("Invalid credential")
    return password_change_form(data,lambda current:sync_call(verify,stored,current),**options)

def password_change_cas(data,stored,verify,hasher,compare_exchange,**options):
    from .orm_tools import sync_call
    if not callable(hasher) or not callable(compare_exchange):raise TypeError("Expected credential callbacks")
    password=password_change_verified(data,stored,verify,**options)
    encoded=sync_call(hasher,password)
    if not isinstance(encoded,str) or not encoded or encoded==stored:raise ValueError("Invalid replacement hash")
    if sync_call(compare_exchange,stored,encoded) is not True:raise RuntimeError("Credential changed")
    return True

def password_change_cas_service(load,verify,hasher,save):
    from .orm_tools import sync_call
    if any(not callable(v) for v in (load,verify,hasher,save)):raise TypeError("Expected adapters")
    def change(identity,data,**options):
        return password_change_cas(data,sync_call(load,identity),verify,hasher,lambda old,new:sync_call(save,identity,old,new),**options)
    return change

def password_pair_public_error():
    from starlette.responses import JSONResponse
    return JSONResponse({"message":"Invalid password or confirmation"},status_code=422,headers={"Cache-Control":"no-store"})

def password_reset_token(data,*,field="token",maximum=2048):
    _fields(field)
    if not isinstance(data,Mapping) or type(maximum) is not int or not 1<=maximum<=4096:raise ValueError("Invalid reset")
    value=data.get(field)
    if not isinstance(value,str) or not 1<=len(value)<=maximum or any(ord(c)<33 or ord(c)>126 for c in value):raise ValueError("Invalid token")
    return value

def password_reset_checked(data,consume,hasher,*,token_field="token",**options):
    from .orm_tools import sync_call
    field=options.get("field","password")
    confirmation=options.get("confirmation_field","password_confirmation")
    _fields(token_field,field,confirmation)
    if not callable(consume) or not callable(hasher):raise TypeError("Expected reset callbacks")
    data=_snapshot(data)
    token=password_reset_token(data,field=token_field)
    encoded=password_pair_hash(data,hasher,**options)
    if sync_call(consume,token,encoded) is not True:raise PermissionError("Reset rejected")
    return True

def password_change_public_result(changed):
    if changed is not True:raise ValueError("Credential update incomplete")
    from starlette.responses import JSONResponse
    return JSONResponse({"changed":True},headers={"Cache-Control":"no-store"})
