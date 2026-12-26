"""Configuration for password creation policy; existing login passwords are not revalidated."""
import os
import re
from .auth_password_input_policy import PasswordPolicy

def password_policy_from_env(environ=None):
    env=os.environ if environ is None else environ
    def integer(name,default):
        value=env.get(name,str(default))
        if not isinstance(value,str) or not re.fullmatch(r"[0-9]{1,4}",value):
            raise ValueError("Invalid "+name)
        return int(value)
    minimum=integer("PYWEB_PASSWORD_MIN_LENGTH",12)
    maximum=integer("PYWEB_PASSWORD_MAX_BYTES",1024)
    if minimum<12:raise ValueError("Password minimum cannot be below the framework baseline")
    return PasswordPolicy(min_length=minimum,max_bytes=maximum)

def password_blocklist_from_env(environ=None):
    """Load an optional local SHA-256 digest inventory at application startup."""
    env=os.environ if environ is None else environ
    path=env.get("PYWEB_PASSWORD_BLOCKLIST_FILE","")
    if path=="":return None
    if not isinstance(path,str) or len(path)>4096 or "\x00" in path:raise ValueError("Invalid blocklist path")
    from .password_blocklist import DigestPasswordBlocklist
    return DigestPasswordBlocklist.from_file(path)
