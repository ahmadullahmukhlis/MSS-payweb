from dataclasses import dataclass
import inspect
@dataclass(frozen=True)
class PasswordPolicy:
    min_length:int=15
    max_bytes:int=1024
    def __post_init__(self):
        if type(self.min_length) is not int or not 8<=self.min_length<=128 or type(self.max_bytes) is not int or not 512<=self.max_bytes<=4096: raise ValueError("Invalid password policy")
    def validate(self,password,*,blocklist=None):
        if blocklist is not None and (not callable(blocklist) or inspect.iscoroutinefunction(blocklist)): raise TypeError("Synchronous blocklist required")
        if not isinstance(password,str) or len(password)<self.min_length: raise ValueError("Password too short")
        if len(password)>self.max_bytes: raise ValueError("Password too long")
        try: encoded=password.encode("utf-8")
        except UnicodeError: raise ValueError("Invalid password encoding") from None
        if len(encoded)>self.max_bytes: raise ValueError("Password too long")
        if blocklist is not None:
            result=blocklist(password)
            if inspect.isawaitable(result):
                if inspect.iscoroutine(result):result.close()
                raise TypeError("Synchronous blocklist required")
            if type(result) is not bool: raise TypeError("Blocklist must return a boolean")
            if result: raise ValueError("Choose a different password")
        return password

    def character_count(self,password):
        if not isinstance(password,str):raise ValueError("Expected password string")
        return len(password)

    def byte_count(self,password):
        if not isinstance(password,str):raise ValueError("Expected password string")
        try:return len(password.encode("utf-8"))
        except UnicodeError:raise ValueError("Invalid password encoding") from None

    def meets_minimum(self,password):
        return self.character_count(password)>=self.min_length

    def fits_byte_budget(self,password):
        return self.byte_count(password)<=self.max_bytes

    def policy_description(self):
        return {"minimum_characters":self.min_length,"maximum_utf8_bytes":self.max_bytes}

    def with_minimum(self,minimum):
        return PasswordPolicy(min_length=minimum,max_bytes=self.max_bytes)

    def with_byte_budget(self,maximum):
        return PasswordPolicy(min_length=self.min_length,max_bytes=maximum)

    def confirm(self,password,confirmation,*,blocklist=None):
        import hmac
        if not isinstance(confirmation,str) or len(confirmation)>self.max_bytes:raise ValueError("Password confirmation mismatch")
        checked=self.validate(password)
        try:
            encoded=confirmation.encode("utf-8")
            if len(encoded)>self.max_bytes or not hmac.compare_digest(checked.encode("utf-8"),encoded):raise ValueError("Password confirmation mismatch")
        except UnicodeError:raise ValueError("Password confirmation mismatch") from None
        return self.validate(checked,blocklist=blocklist)

    def require_changed(self,password,*,matches_current,blocklist=None):
        if not callable(matches_current):raise TypeError("Current password checker required")
        checked=self.validate(password,blocklist=blocklist)
        from .orm_tools import sync_call
        result=sync_call(matches_current,checked)
        if result is not False:raise ValueError("Choose a different password")
        return checked

    def validate_with_checks(self,password,*,blocklist=None,checks=()):
        if not isinstance(checks,(list,tuple)) or len(checks)>20 or any(not callable(c) for c in checks):raise ValueError("Invalid password checks")
        checked=self.validate(password,blocklist=blocklist)
        from .orm_tools import sync_call
        if not all(sync_call(check,checked) is True for check in checks):raise ValueError("Password policy check failed")
        return checked

def password_policy_from_config(config):
    if not isinstance(config,dict) or set(config)!={"minimum_characters","maximum_utf8_bytes"}:
        raise ValueError("Invalid password configuration")
    return PasswordPolicy(min_length=config["minimum_characters"],max_bytes=config["maximum_utf8_bytes"])


def password_policy_stricter(left,right):
    if not isinstance(left,PasswordPolicy) or not isinstance(right,PasswordPolicy):raise TypeError("Expected policies")
    return PasswordPolicy(min_length=max(left.min_length,right.min_length),max_bytes=min(left.max_bytes,right.max_bytes))


def password_policy_report(policy):
    if not isinstance(policy,PasswordPolicy):raise TypeError("Expected policy")
    return policy.policy_description()


def password_policy_registry(configs):
    if not isinstance(configs,dict) or not 1<=len(configs)<=100 or any(not isinstance(name,str) or not name.strip() or len(name)>128 for name in configs):
        raise ValueError("Invalid policy inventory")
    return {name:password_policy_from_config(config) for name,config in configs.items()}


def password_policy_select(configs,name):
    policies=password_policy_registry(configs)
    if not isinstance(name,str):raise ValueError('Invalid policy name')
    if name not in policies:raise KeyError(name)
    return policies[name]


def password_blocklist_union(*checks):
    from .orm_tools import sync_call
    if not 1<=len(checks)<=20 or any(not callable(check) for check in checks):raise ValueError("Invalid blocklists")
    def blocked(password):
        for check in checks:
            result=sync_call(check,password)
            if type(result) is not bool:raise TypeError("Blocklist must return boolean")
            if result:return True
        return False
    return blocked


def password_policy_validate_named(configs,name,password,*,blocklist=None):
    return password_policy_select(configs,name).validate(password,blocklist=blocklist)


def password_confirm_change(policy,password,confirmation,*,matches_current,blocklist=None):
    if not isinstance(policy,PasswordPolicy):raise TypeError("Expected policy")
    checked=policy.confirm(password,confirmation,blocklist=blocklist)
    return policy.require_changed(checked,matches_current=matches_current)


def password_change_checked(policy,password,confirmation,*,verify_current,matches_current,hash_password,persist,blocklist=None):
    from .orm_tools import sync_call
    if any(not callable(fn) for fn in (verify_current,matches_current,hash_password,persist)):
        raise TypeError("Credential callbacks required")
    if sync_call(verify_current) is not True:raise PermissionError("Credential change denied")
    checked=password_confirm_change(policy,password,confirmation,matches_current=matches_current,blocklist=blocklist)
    encoded=sync_call(hash_password,checked)
    if not isinstance(encoded,str) or not encoded:raise ValueError("Invalid encoded password")
    if sync_call(persist,encoded) is not True:raise RuntimeError("Credential change not persisted")
    return True


def password_policy_changes(previous,current):
    before=password_policy_report(previous);after=password_policy_report(current)
    return {key:{"previous":before[key],"current":after[key]} for key in before if before[key]!=after[key]}

def password_policy_tightens(previous,current):
    if not isinstance(previous,PasswordPolicy) or not isinstance(current,PasswordPolicy):raise TypeError("Expected policy")
    return current.min_length>=previous.min_length and current.max_bytes<=previous.max_bytes

def password_policy_require_tightening(previous,current):
    if not password_policy_tightens(previous,current):raise ValueError("Password policy weakened")
    return current

def password_policy_effective(configs,names):
    policies=password_policy_registry(configs)
    if not isinstance(names,(list,tuple)) or not names or len(names)>100 or any(not isinstance(k,str) or k not in policies for k in names) or len(set(names))!=len(names):raise ValueError("Invalid selection")
    result=policies[names[0]]
    for key in names[1:]:result=password_policy_stricter(result,policies[key])
    return result

def password_policy_registry_changes(previous,current):
    a,b=map(password_policy_registry,(previous,current))
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"weakened":tuple(k for k in a if k in b and not password_policy_tightens(a[k],b[k]))}

def password_policy_require_registry(previous,current):
    report=password_policy_registry_changes(previous,current)
    if report["removed"] or report["weakened"]:raise ValueError("Password policy regression")
    return report

async def password_async_validate(policy,password,*,blocklist=None):
    from inspect import isawaitable
    checked=policy.validate(password)
    if blocklist is not None:
        if not callable(blocklist):raise TypeError("Expected blocklist")
        result=blocklist(checked)
        if isawaitable(result):result=await result
        if type(result) is not bool:raise TypeError("Expected boolean")
        if result:raise ValueError("Choose a different password")
    return checked

async def password_async_confirm(policy,password,confirmation,*,blocklist=None):
    checked=policy.confirm(password,confirmation)
    return await password_async_validate(policy,checked,blocklist=blocklist)

async def password_async_change(policy,password,confirmation,*,verify_current,matches_current,hash_password,persist,blocklist=None):
    from inspect import isawaitable
    async def call(fn,*args):
        if not callable(fn):raise TypeError("Expected callback")
        value=fn(*args)
        return await value if isawaitable(value) else value
    if await call(verify_current) is not True:raise PermissionError("Credential change denied")
    checked=await password_async_confirm(policy,password,confirmation,blocklist=blocklist)
    if await call(matches_current,checked) is not False:raise ValueError("Choose a different password")
    encoded=await call(hash_password,checked)
    if not isinstance(encoded,str) or not encoded:raise ValueError("Invalid encoded password")
    if await call(persist,encoded) is not True:raise RuntimeError("Credential change not persisted")
    return True

def password_policy_public_document(policy):
    return {"password":password_policy_report(policy),"confirmation_required":True}

def password_policy_digest(policy):
    import hashlib,json
    return hashlib.sha256(json.dumps(password_policy_public_document(policy),sort_keys=True,separators=(",",":")).encode()).hexdigest()
