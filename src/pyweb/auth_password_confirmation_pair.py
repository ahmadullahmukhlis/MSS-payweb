"""Validate enrollment/reset form pairs without normalizing passwords."""
import hmac
from .auth_password_input_policy import PasswordPolicy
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
    from collections.abc import Mapping
    if not isinstance(data,Mapping) or field==confirmation_field or field not in data or confirmation_field not in data: raise ValueError('Invalid password form')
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
    if not callable(verify_current) or not isinstance(data,dict) or not isinstance(data.get(current_field),str): raise ValueError('Current password required')
    current=data[current_field]
    if sync_call(verify_current,current) is not True: raise PermissionError('Password change denied')
    password=password_pair_from_form(data,**options)
    if hmac.compare_digest(current.encode(),password.encode()): raise ValueError('Password must change')
    return password


def password_pair_rule(**options):
    return lambda data:not password_form_errors(data,**options)


def password_reset_apply(data,consume,hasher,*,token_field='token',**options):
    from .orm_tools import sync_call
    if not callable(consume) or not isinstance(data,dict) or not isinstance(data.get(token_field),str) or not data[token_field]: raise ValueError('Invalid reset request')
    encoded=password_pair_hash(data,hasher,**options)
    if sync_call(consume,data[token_field],encoded) is not True: raise PermissionError('Reset rejected')
    return True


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
