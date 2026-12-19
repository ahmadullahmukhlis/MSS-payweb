import re

class ChannelPolicy:
    def __init__(self):
        self.rules=[]
    def register(self,pattern,authorize):
        if len(self.rules)>=100 or not callable(authorize): raise ValueError("Invalid channel rule")
        parts=pattern.split(".")
        names=set()
        expressions=[]
        for part in parts:
            if re.fullmatch(r"\{[A-Za-z_][A-Za-z0-9_]*\}",part):
                name=part[1:-1]
                if name in names: raise ValueError("Duplicate parameter")
                names.add(name)
                expressions.append(f"(?P<{name}>[A-Za-z0-9_-]+)")
            elif re.fullmatch(r"[A-Za-z0-9_-]+",part):
                expressions.append(re.escape(part))
            else: raise ValueError("Invalid channel pattern")
        self.rules.append((re.compile(r"\.".join(expressions)),authorize))
    def __call__(self,user,channel):
        if user is None or not isinstance(channel,str) or not 1<=len(channel)<=160:return False
        matches=[(rule.fullmatch(channel),callback) for rule,callback in self.rules]
        matched=[(match,callback) for match,callback in matches if match]
        if len(matched)!=1:return False
        match,callback=matched[0]
        return callback(user,**match.groupdict()) is True

def validate_channel(channel):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*",channel):raise ValueError("Invalid channel")
    return channel

def validate_pattern(pattern):
    if not isinstance(pattern,str) or not 1<=len(pattern)<=160:raise ValueError("Invalid pattern")
    probe=ChannelPolicy();probe.register(pattern,lambda *a,**k:False)
    return pattern

def matching_rules(policy,channel):
    validate_channel(channel)
    return tuple((index,match.groupdict()) for index,(rule,_) in enumerate(policy.rules) if (match:=rule.fullmatch(channel)))

def match_report(policy,channel):
    matches=matching_rules(policy,channel)
    return {"count":len(matches),"ambiguous":len(matches)>1,"matched":len(matches)==1}

def register_checked(policy,pattern,authorize):
    validate_pattern(pattern)
    probe=ChannelPolicy();probe.register(pattern,authorize)
    rule=probe.rules[0][0]
    if any(r.pattern==rule.pattern for r,_ in policy.rules):raise ValueError("Duplicate rule")
    policy.register(pattern,authorize)
    return policy

def compile_policy(entries):
    if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100:raise ValueError("Invalid rules")
    policy=ChannelPolicy()
    for pattern,authorize in entries:register_checked(policy,pattern,authorize)
    return policy

def authorize_channel(policy,user,channel):
    validate_channel(channel)
    return user is not None and policy(user,channel) is True

def require_channel(policy,user,channel):
    if not authorize_channel(policy,user,channel):raise PermissionError("Channel denied")
    return channel

def ambiguous_channels(policy,channels):
    if not isinstance(channels,(list,tuple)) or len(channels)>1000:raise ValueError("Invalid channels")
    return tuple(c for c in dict.fromkeys(channels) if match_report(policy,c)["ambiguous"])

def require_unambiguous(policy,channels):
    if ambiguous_channels(policy,channels):raise ValueError("Ambiguous channel policy")
    return policy
