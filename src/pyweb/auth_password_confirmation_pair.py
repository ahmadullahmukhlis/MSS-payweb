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
