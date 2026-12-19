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
