import re

class ChannelPolicy:
    def __init__(self):
        self.rules=[]
        self._shapes=set()
    def register(self,pattern,authorize):
        if len(self.rules)>=100 or not callable(authorize) or not isinstance(pattern,str) or not 1<=len(pattern)<=160:raise ValueError("Invalid channel rule")
        parts=pattern.split(".")
        names=set();expressions=[];shape=[]
        for part in parts:
            if re.fullmatch(r"\{[A-Za-z_][A-Za-z0-9_]*\}",part):
                name=part[1:-1]
                if name in names:raise ValueError("Duplicate parameter")
                names.add(name)
                expressions.append(f"(?P<{name}>[A-Za-z0-9_-]+)")
                shape.append(None)
            elif re.fullmatch(r"[A-Za-z0-9_-]+",part):
                expressions.append(re.escape(part));shape.append(part)
            else:raise ValueError("Invalid channel pattern")
        key=tuple(shape)
        if key in self._shapes:raise ValueError("Duplicate channel shape")
        self.rules.append((re.compile(r"\.".join(expressions)),authorize))
        self._shapes.add(key)
    def __call__(self,user,channel):
        if user is None or not isinstance(channel,str) or not 1<=len(channel)<=160:return False
        matches=[(rule.fullmatch(channel),callback) for rule,callback in self.rules]
        matched=[(match,callback) for match,callback in matches if match]
        if len(matched)!=1:return False
        match,callback=matched[0]
        return callback(user,**match.groupdict()) is True

def validate_pattern(pattern):
    if not isinstance(pattern,str) or not 1<=len(pattern)<=160:raise ValueError("Invalid channel pattern")
    probe=ChannelPolicy();probe.register(pattern,lambda *a,**k:False)
    return pattern

def pattern_parameters(pattern):
    return tuple(p[1:-1] for p in validate_pattern(pattern).split(".") if p.startswith("{"))

def render_channel(pattern,parameters):
    names=pattern_parameters(pattern)
    if not isinstance(parameters,dict) or set(parameters)!=set(names) or any(not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_-]+",v) for v in parameters.values()):raise ValueError("Invalid channel parameters")
    channel=".".join(parameters[p[1:-1]] if p.startswith("{") else p for p in pattern.split("."))
    if len(channel)>160:raise ValueError("Channel too long")
    return channel

def channel_parameters(pattern,channel):
    validate_pattern(pattern)
    if not isinstance(channel,str) or not 1<=len(channel)<=160:raise ValueError("Invalid channel")
    probe=ChannelPolicy();probe.register(pattern,lambda *a,**k:False)
    match=probe.rules[0][0].fullmatch(channel)
    return match.groupdict() if match else None

def rule_matches(policy,channel):
    if not isinstance(channel,str) or not 1<=len(channel)<=160:raise ValueError("Invalid channel")
    return tuple(i for i,(rule,_) in enumerate(policy.rules) if rule.fullmatch(channel))

def channel_decision(policy,user,channel):
    matches=rule_matches(policy,channel)
    return {"matched_rules":len(matches),"allowed":policy(user,channel) if len(matches)==1 else False}

def require_channel(policy,user,channel):
    if not policy(user,channel):raise PermissionError("Channel denied")
    return channel

def authorize_channels(policy,user,channels):
    if not isinstance(channels,(list,tuple)) or len(channels)>100 or any(not isinstance(c,str) or not 1<=len(c)<=160 for c in channels):raise ValueError("Invalid channel selection")
    return {channel:policy(user,channel) for channel in dict.fromkeys(channels)}

def register_batch(policy,entries):
    if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100-len(policy.rules):raise ValueError("Invalid rule batch")
    probe=ChannelPolicy()
    for pattern,callback in entries:probe.register(validate_pattern(pattern),callback)
    compiled=[rule.pattern for rule,_ in [*policy.rules,*probe.rules]]
    if len(set(compiled))!=len(compiled):raise ValueError("Duplicate rule")
    policy.rules.extend(probe.rules)
    return len(probe.rules)

def policy_report(policy,channels):
    if not isinstance(channels,(list,tuple)) or len(channels)>100:raise ValueError("Invalid channel selection")
    counts={c:len(rule_matches(policy,c)) for c in channels}
    return {"rules":len(policy.rules),"unmatched":tuple(c for c,n in counts.items() if n==0),"ambiguous":tuple(c for c,n in counts.items() if n>1)}

def validate_channel(channel):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*",channel):raise ValueError("Invalid channel")
    return channel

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

def ambiguous_channels(policy,channels):
    if not isinstance(channels,(list,tuple)) or len(channels)>1000:raise ValueError("Invalid channels")
    return tuple(c for c in dict.fromkeys(channels) if match_report(policy,c)["ambiguous"])

def require_unambiguous(policy,channels):
    if ambiguous_channels(policy,channels):raise ValueError("Ambiguous channel policy")
    return policy
