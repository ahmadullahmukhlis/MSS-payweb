"""Small, independently usable framework services; no external service implied."""
from .watcher_hooks import observed, run_scheduled
import asyncio, inspect, json, time, threading
from importlib.metadata import entry_points
from sqlalchemy import String, Integer, Text, select, or_, delete
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model
from .core import ServiceProvider

class Flag(Model):
    __tablename__='feature_flags'
    name:Mapped[str]=mapped_column(String(150),primary_key=True)
    enabled:Mapped[int]=mapped_column(Integer,default=0)
class Flags:
    def __init__(self,db): self.db=db
    def set(self,name,enabled):
        if not isinstance(name,str) or not 1<=len(name)<=150 or not name.strip() or type(enabled) is not bool:
            raise ValueError("Invalid feature flag")
        with self.db.transaction() as s: s.merge(Flag(name=name,enabled=int(enabled)))
    def set_many(self,values):
        """Persist validated boolean feature flags within one transaction."""
        if not isinstance(values,dict) or len(values)>500 or any(not isinstance(name,str) or not 1<=len(name)<=150 or not name.strip() or type(enabled) is not bool for name,enabled in values.items()):
            raise ValueError("Invalid feature flag batch")
        if not values:return 0
        with self.db.transaction() as session:
            for name,enabled in values.items():
                session.merge(Flag(name=name,enabled=int(enabled)))
        return len(values)

    def snapshot(self,names):
        """Read selected flags in one query; missing flags are disabled."""
        if not isinstance(names,(list,tuple)) or len(names)>500 or any(not isinstance(name,str) or not 1<=len(name)<=150 for name in names) or len(set(names))!=len(names):
            raise ValueError("Invalid flag selection")
        if not names:return {}
        with self.db.transaction() as session:
            rows=dict(session.execute(select(Flag.name,Flag.enabled).where(Flag.name.in_(names))).all())
        return {name:bool(rows.get(name,False)) for name in names}

    def forget(self,name):
        """Remove one flag so subsequent reads use the disabled default."""
        if not isinstance(name,str) or not 1<=len(name)<=150:raise ValueError("Invalid flag name")
        with self.db.transaction() as session:
            return session.execute(delete(Flag).where(Flag.name==name)).rowcount==1

    def forget_many(self,names):
        """Remove selected flags in one transaction."""
        if not isinstance(names,(list,tuple)) or len(names)>500 or any(not isinstance(name,str) or not 1<=len(name)<=150 or not name.strip() for name in names) or len(set(names))!=len(names):
            raise ValueError("Invalid flag selection")
        if not names:return 0
        with self.db.transaction() as session:
            return session.execute(delete(Flag).where(Flag.name.in_(names))).rowcount

    def active(self,name):
        with self.db.transaction() as s:
            flag=s.get(Flag,name); return bool(flag and flag.enabled)

    def defined(self,name):
        if not isinstance(name,str) or not 1<=len(name)<=150: raise ValueError('Invalid flag name')
        with self.db.transaction() as s: return s.get(Flag,name) is not None

    def all(self,*,limit=500):
        if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid flag budget')
        with self.db.transaction() as s: return {name:bool(enabled) for name,enabled in s.execute(select(Flag.name,Flag.enabled).order_by(Flag.name).limit(limit))}

    def enabled_names(self,*,limit=500):
        if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid flag budget')
        with self.db.transaction() as s: return tuple(s.scalars(select(Flag.name).where(Flag.enabled==1).order_by(Flag.name).limit(limit)))

    def disabled_names(self,*,limit=500):
        if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid flag budget')
        with self.db.transaction() as s: return tuple(s.scalars(select(Flag.name).where(Flag.enabled==0).order_by(Flag.name).limit(limit)))

    def count(self,*,enabled=None):
        from sqlalchemy import func
        if enabled is not None and type(enabled) is not bool: raise ValueError('Invalid flag state')
        stmt=select(func.count()).select_from(Flag)
        if enabled is not None: stmt=stmt.where(Flag.enabled==int(enabled))
        with self.db.transaction() as s: return s.scalar(stmt)

    def all_active(self,names):
        return bool(names) and all(self.snapshot(names).values())

    def any_active(self,names):
        return any(self.snapshot(names).values())

    def enable(self,*names):
        if not names or len(names)>500 or len(set(names))!=len(names): raise ValueError('Invalid flag selection')
        return self.set_many(dict.fromkeys(names,True))

    def disable(self,*names):
        if not names or len(names)>500 or len(set(names))!=len(names): raise ValueError('Invalid flag selection')
        return self.set_many(dict.fromkeys(names,False))

    def compare_and_set(self,name,expected,enabled):
        from sqlalchemy import update
        if not isinstance(name,str) or not 1<=len(name)<=150 or type(expected) is not bool or type(enabled) is not bool: raise ValueError('Invalid flag transition')
        with self.db.transaction() as s: return s.execute(update(Flag).where(Flag.name==name,Flag.enabled==int(expected)).values(enabled=int(enabled))).rowcount==1


    def state(self, name):
        if not isinstance(name,str) or not 1<=len(name)<=150:
            raise ValueError("Invalid flag")
        with self.db.transaction() as s:
            row=s.get(Flag,name)
            return None if row is None else bool(row.enabled)

    def defined_snapshot(self, names):
        if not isinstance(names,(list,tuple)) or len(names)>500 or any(not isinstance(n,str) or not 1<=len(n)<=150 for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid selection")
        with self.db.transaction() as s:
            rows=dict(s.execute(select(Flag.name,Flag.enabled).where(Flag.name.in_(names))).all())
        return {n:None if n not in rows else bool(rows[n]) for n in names}

    def missing_names(self, names):
        return tuple(n for n,v in self.defined_snapshot(names).items() if v is None)

    def require_active(self, name):
        if not self.active(name):
            raise PermissionError("Feature disabled")
        return True

    def toggle_existing(self, name):
        from sqlalchemy import update,case
        if not isinstance(name,str) or not 1<=len(name)<=150:
            raise ValueError("Invalid flag")
        with self.db.transaction() as s:
            stmt=update(Flag).where(Flag.name==name).values(enabled=case((Flag.enabled==1,0),else_=1)).returning(Flag.enabled)
            result=s.execute(stmt).scalar_one_or_none()
            if result is None:
                raise KeyError(name)
            return bool(result)

    def set_if_missing(self, name, enabled):
        from sqlalchemy.exc import IntegrityError
        if not isinstance(name,str) or not 1<=len(name)<=150 or not name.strip() or type(enabled) is not bool:
            raise ValueError("Invalid flag")
        try:
            with self.db.transaction() as s:
                s.add(Flag(name=name,enabled=int(enabled)))
                s.flush()
            return True
        except IntegrityError:
            if self.defined(name):
                return False
            raise

    def page_after(self, *, after="", limit=100):
        if not isinstance(after,str) or len(after)>150 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid page")
        with self.db.transaction() as s:
            rows=s.execute(select(Flag.name,Flag.enabled).where(Flag.name>after).order_by(Flag.name).limit(limit+1)).all()
        return {"items":{n:bool(v) for n,v in rows[:limit]},"next_cursor":rows[limit-1][0] if len(rows)>limit else None}

    def rollout_bucket(self, name, subject, *, salt=""):
        import hashlib,json
        if any(not isinstance(v,str) or len(v)>4096 for v in (name,subject,salt)) or not name or not subject:
            raise ValueError("Invalid rollout identity")
        encoded=json.dumps([name,subject,salt],ensure_ascii=False,separators=(",",":")).encode("utf-8")
        return int.from_bytes(hashlib.sha256(encoded).digest()[:8],"big") % 10000

    def active_for(self, name, subject, *, basis_points=10000, salt=""):
        if type(basis_points) is not int or not 0<=basis_points<=10000:
            raise ValueError("Invalid rollout percentage")
        bucket=self.rollout_bucket(name,subject,salt=salt)
        return self.active(name) and bucket<basis_points

    def rollout_snapshot(self, names, subject, *, basis_points=10000, salt=""):
        if type(basis_points) is not int or not 0<=basis_points<=10000:
            raise ValueError("Invalid rollout percentage")
        states=self.snapshot(names)
        buckets={n:self.rollout_bucket(n,subject,salt=salt) for n in states}
        return {n:enabled and buckets[n]<basis_points for n,enabled in states.items()}


class Search:
    """Database substring search with explicit allowlisted fields, not a ranked full-text engine."""
    def __init__(self,model,fields):
        from .orm_tools import column
        if isinstance(fields,(str,bytes)):raise ValueError("Expected search field sequence")
        from itertools import islice
        names=tuple(islice(fields,65))
        if not 1<=len(names)<=64 or any(not isinstance(name,str) for name in names) or len(set(names))!=len(names):
            raise ValueError("Invalid search field selection")
        self.model=model
        self.fields=names
        self._columns=tuple(column(model,name) for name in names)
        if any(not isinstance(attr.type,(String,Text)) for attr in self._columns):
            raise TypeError("Search requires text columns")

    def query(self,session,text):
        if not isinstance(text,str) or not 1<=len(text)<=4096 or not text.strip():
            raise ValueError("Search requires a bounded nonempty term")
        return self.model.query(session).filter(or_(*(attr.icontains(text,autoescape=True) for attr in self._columns)))

    def query_all(self,session,terms):
        from sqlalchemy import and_
        if not isinstance(terms,(tuple,list)) or not 1<=len(terms)<=20 or any(not isinstance(t,str) or not t.strip() or len(t)>4096 for t in terms): raise ValueError('Invalid terms')
        return self.model.query(session).filter(and_(*(or_(*(a.icontains(t,autoescape=True) for a in self._columns)) for t in terms)))

    def query_any(self,session,terms):
        if not isinstance(terms,(tuple,list)) or not 1<=len(terms)<=20 or any(not isinstance(t,str) or not t.strip() or len(t)>4096 for t in terms): raise ValueError('Invalid terms')
        return self.model.query(session).filter(or_(*(a.icontains(t,autoescape=True) for a in self._columns for t in terms)))

    def in_fields(self,*fields):
        if not fields or not set(fields)<=set(self.fields): raise ValueError('Unknown search field')
        return Search(self.model,fields)

    def exact(self,session,text):
        if not isinstance(text,str) or not text.strip() or len(text)>4096: raise ValueError('Invalid search term')
        from sqlalchemy import func
        return self.model.query(session).filter(or_(*(func.lower(a)==text.lower() for a in self._columns)))

    def prefix(self,session,text):
        if not isinstance(text,str) or not text.strip() or len(text)>4096: raise ValueError('Invalid search term')
        return self.model.query(session).filter(or_(*(a.istartswith(text,autoescape=True) for a in self._columns)))

    def suffix(self,session,text):
        if not isinstance(text,str) or not text.strip() or len(text)>4096: raise ValueError('Invalid search term')
        return self.model.query(session).filter(or_(*(a.iendswith(text,autoescape=True) for a in self._columns)))

    def exclude(self,session,text):
        from sqlalchemy import and_,func
        if not isinstance(text,str) or not text.strip() or len(text)>4096: raise ValueError('Invalid search term')
        return self.model.query(session).filter(and_(*(or_(a.is_(None),~a.icontains(text,autoescape=True)) for a in self._columns)))

    def count(self,session,text):
        return self.query(session,text).count()

    def page(self,session,text,*,page=1,per_page=20):
        return self.query(session,text).page(page=page,per_page=per_page)

    def exists(self,session,text):
        return self.query(session,text).exists()


    def exact_all(self,session,text):
        from sqlalchemy import and_,func
        if not isinstance(text,str) or not text.strip() or len(text)>4096:
            raise ValueError("Invalid search term")
        return self.model.query(session).filter(and_(*(func.lower(a)==text.lower() for a in self._columns)))

    def prefix_all(self,session,text):
        from sqlalchemy import and_
        if not isinstance(text,str) or not text.strip() or len(text)>4096:
            raise ValueError("Invalid search term")
        return self.model.query(session).filter(and_(*(a.istartswith(text,autoescape=True) for a in self._columns)))

    def suffix_all(self,session,text):
        from sqlalchemy import and_
        if not isinstance(text,str) or not text.strip() or len(text)>4096:
            raise ValueError("Invalid search term")
        return self.model.query(session).filter(and_(*(a.iendswith(text,autoescape=True) for a in self._columns)))

    def exclude_fields(self,*fields):
        if not fields or any(not isinstance(f,str) or f not in self.fields for f in fields):
            raise ValueError("Unknown search field")
        remaining=tuple(f for f in self.fields if f not in fields)
        if not remaining:
            raise ValueError("At least one field required")
        return Search(self.model,remaining)

    def query_tokens(self,session,text,*,require_all=True):
        if not isinstance(text,str) or len(text)>4096 or type(require_all) is not bool:
            raise ValueError("Invalid token search")
        terms=list(dict.fromkeys(text.split()))
        return self.query_all(session,terms) if require_all else self.query_any(session,terms)

    def query_within(self,query,text):
        from .database import Query
        if not isinstance(query,Query) or query.model is not self.model or not isinstance(text,str) or not 1<=len(text)<=4096 or not text.strip():
            raise ValueError("Invalid search query")
        return query.filter(or_(*(attr.icontains(text,autoescape=True) for attr in self._columns)))

    def first_match(self,session,text,*,order_by,descending=False):
        if type(descending) is not bool:
            raise ValueError("Invalid ordering")
        from .orm_tools import column
        column(self.model,order_by)
        return self.query(session,text).order_by(order_by,descending=descending).first()

    def match_values(self,session,text,field,*,limit=100):
        if type(limit) is not int or not 1<=limit<=1000:
            raise ValueError("Invalid projection budget")
        from .orm_tools import column
        column(self.model,field)
        return self.query(session,text).limit(limit).pluck(field)

    def count_fields(self,session,text):
        if not isinstance(text,str) or not text.strip() or len(text)>4096:
            raise ValueError("Invalid search term")
        return {name:self.in_fields(name).count(session,text) for name in self.fields}

    def matching_fields(self,session,text):
        return tuple(name for name,count in self.count_fields(session,text).items() if count)


class RolePolicy:
    def __init__(self,permissions):
        from collections.abc import Mapping
        if not isinstance(permissions,Mapping):raise TypeError("Expected role mapping")
        result={}
        for role,values in permissions.items():
            if not isinstance(role,str) or not role.strip() or isinstance(values,(str,bytes)):
                raise ValueError("Invalid role permissions")
            abilities=frozenset(values)
            if any(not isinstance(ability,str) or not ability.strip() for ability in abilities):
                raise ValueError("Invalid ability name")
            result[role]=abilities
        self.permissions=result
    def abilities(self,roles):
        """Return the union of permissions granted by selected roles."""
        if isinstance(roles,(str,bytes)):raise TypeError("Expected role iterable")
        return frozenset(ability for role in roles for ability in self.permissions.get(role,()))

    def allows_all(self,roles,abilities):
        if isinstance(abilities,(str,bytes)):raise TypeError("Expected ability iterable")
        required=frozenset(abilities)
        return bool(required) and required<=self.abilities(roles)

    def allows_any(self,roles,abilities):
        if isinstance(abilities,(str,bytes)):raise TypeError("Expected ability iterable")
        return bool(self.abilities(roles).intersection(abilities))

    def allows(self,roles,ability):
        """Require a role iterable, never interpret a role string as characters."""
        return ability in self.abilities(roles)

    def roles(self):
        return tuple(self.permissions)

    def known_role(self,role):
        return isinstance(role,str) and role in self.permissions

    def roles_for(self,ability):
        if not isinstance(ability,str) or not ability:raise ValueError("Invalid ability")
        return tuple(role for role,abilities in self.permissions.items() if ability in abilities)

    def missing_abilities(self,roles,required):
        if isinstance(required,(str,bytes)):raise TypeError("Expected ability iterable")
        return frozenset(required)-self.abilities(roles)

    def authorize(self,roles,ability):
        if not self.allows(roles,ability):raise PermissionError("Role permission denied")

    def known_roles(self, roles):
        if not isinstance(roles, (tuple, list)) or len(roles) > 1000 or any(not isinstance(r, str) or not r for r in roles):
            raise ValueError("Invalid role selection")
        return tuple(dict.fromkeys(r for r in roles if self.known_role(r)))

    def unknown_roles(self, roles):
        if not isinstance(roles, (tuple, list)) or len(roles) > 1000 or any(not isinstance(r, str) or not r for r in roles):
            raise ValueError("Invalid role selection")
        return tuple(dict.fromkeys(r for r in roles if not self.known_role(r)))

    def require_known_roles(self, roles):
        if self.unknown_roles(roles):
            raise PermissionError("Unknown role")
        return tuple(roles)

    def all_abilities(self):
        return frozenset(ability for abilities in self.permissions.values() for ability in abilities)

    def common_abilities(self, roles):
        roles = self.require_known_roles(roles)
        return frozenset.intersection(*(self.permissions[r] for r in roles)) if roles else frozenset()

    def exclusive_abilities(self, role):
        if not self.known_role(role):
            raise KeyError(role)
        other = frozenset(ability for key, abilities in self.permissions.items() if key != role for ability in abilities)
        return self.permissions[role] - other

    def ability_sources(self, roles, ability):
        if not isinstance(ability, str) or not ability:
            raise ValueError("Invalid ability")
        return tuple(r for r in self.require_known_roles(roles) if ability in self.permissions[r])

    def with_role(self, role, abilities):
        return RolePolicy({**self.permissions, role: abilities})

    def without_roles(self, roles):
        roles = self.require_known_roles(roles)
        return RolePolicy({r: abilities for r, abilities in self.permissions.items() if r not in roles})

    def compare_role_sets(self, before, after):
        a, b = self.abilities(self.require_known_roles(before)), self.abilities(self.require_known_roles(after))
        return {"granted": b-a, "revoked": a-b, "retained": a & b}


class Notifications:
    def __init__(self): self.channels={}
    def register(self,name,send):
        if not isinstance(name,str) or not 1<=len(name)<=128 or not name.strip() or any(ord(c)<32 or ord(c)==127 for c in name) or not callable(send):
            raise ValueError("Invalid notification channel")
        self.channels[name]=send
    def available_channels(self):
        """Return a stable snapshot of registered channel names."""
        return tuple(self.channels)

    def unregister(self,name):
        if not isinstance(name,str) or not 1<=len(name)<=128:
            raise ValueError("Invalid notification channel")
        return self.channels.pop(name,None) is not None

    @observed('notification','send')
    def send(self,channels,recipient,message):
        from itertools import islice
        if isinstance(channels,(str,bytes)):raise ValueError("Expected channel selection")
        names=tuple(islice(channels,65))
        if not 1<=len(names)<=64 or any(not isinstance(name,str) or name not in self.channels or not callable(self.channels[name]) for name in names) or len(set(names))!=len(names):
            raise ValueError("Invalid notification channel selection")
        handlers=tuple((name,self.channels[name]) for name in names)
        return {name:handler(recipient,message) for name,handler in handlers}

    def has_channel(self,name):
        return isinstance(name,str) and name in self.channels

    def channel_count(self):
        return len(self.channels)

    def register_if_missing(self,name,handler):
        if self.has_channel(name): return False
        self.register(name,handler)
        return True

    def missing_channels(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>64 or any(not isinstance(n,str) or not n for n in names): raise ValueError('Invalid channel selection')
        return tuple(dict.fromkeys(n for n in names if not self.has_channel(n)))

    def has_all_channels(self,names):
        return bool(names) and not self.missing_channels(names)

    def send_to(self,channel,recipient,message):
        return self.send([channel],recipient,message)[channel]

    def send_if(self,condition,channels,recipient,message):
        if type(condition) is not bool: raise TypeError('Expected boolean condition')
        return self.send(channels,recipient,message) if condition else {}

    def send_many(self,channels,recipients,message):
        if not isinstance(channels,(tuple,list)) or not 1<=len(channels)<=64 or not self.has_all_channels(channels) or len(set(channels))!=len(channels): raise ValueError('Invalid channels')
        if not isinstance(recipients,(tuple,list)) or not 1<=len(recipients)<=100: raise ValueError('Invalid recipients')
        return [self.send(channels,recipient,message) for recipient in recipients]

    def send_personalized(self,channels,recipients,compose):
        from .orm_tools import sync_call
        if not callable(compose) or not isinstance(recipients,(tuple,list)) or not 1<=len(recipients)<=100: raise ValueError('Invalid delivery plan')
        if not isinstance(channels,(tuple,list)) or not 1<=len(channels)<=64 or not self.has_all_channels(channels) or len(set(channels))!=len(channels): raise ValueError('Invalid channels')
        messages=[sync_call(compose,r) for r in recipients]
        return [self.send(channels,r,m) for r,m in zip(recipients,messages)]

    def unregister_many(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>64 or any(not isinstance(n,str) or not 1<=len(n)<=128 for n in names) or len(set(names))!=len(names): raise ValueError('Invalid channels')
        return tuple(n for n in names if self.unregister(n))


    def register_many(self, channels):
        from collections.abc import Mapping
        if not isinstance(channels,Mapping) or len(channels)>64 or any(not isinstance(n,str) or not 1<=len(n)<=128 or not n.strip() or any(ord(c)<32 or ord(c)==127 for c in n) or not callable(fn) for n,fn in channels.items()):
            raise ValueError("Invalid channels")
        self.channels.update(channels)
        return len(channels)

    def require_channels(self, names):
        if not names or self.missing_channels(names) or len(set(names))!=len(names):
            raise ValueError("Invalid channel selection")
        return tuple(names)

    def channels_under(self, prefix):
        if not isinstance(prefix,str) or not prefix:
            raise ValueError("Invalid prefix")
        return tuple(n for n in self.available_channels() if n.startswith(prefix))

    def send_settled(self, channels, recipient, message):
        from .orm_tools import sync_call
        names=self.require_channels(channels)
        handlers=tuple((name,self.channels[name]) for name in names)
        results,errors={},{}
        for name,handler in handlers:
            try:
                results[name]=sync_call(handler,recipient,message)
            except Exception as exc:
                errors[name]=exc
        return {"results":results,"errors":errors}

    def send_first_success(self, channels, recipient, message):
        from .orm_tools import sync_call
        handlers=tuple((n,self.channels[n]) for n in self.require_channels(channels))
        last=None
        for name,handler in handlers:
            try:
                return name,sync_call(handler,recipient,message)
            except Exception as exc:
                last=exc
        raise RuntimeError("All notification channels failed") from last

    def send_filtered(self, channels, recipient, message, *, predicate):
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected predicate")
        selected=[n for n in self.require_channels(channels) if sync_call(predicate,n,recipient) is True]
        return self.send(selected,recipient,message) if selected else {}

    def send_per_channel(self, messages, recipient):
        from collections.abc import Mapping
        from .orm_tools import sync_call
        if not isinstance(messages,Mapping):
            raise TypeError("Expected message mapping")
        names=self.require_channels(list(messages))
        handlers=tuple((n,self.channels[n],messages[n]) for n in names)
        return {n:sync_call(fn,recipient,msg) for n,fn,msg in handlers}

    def send_batch_settled(self, channels, recipients, message):
        names=self.require_channels(channels)
        if not isinstance(recipients,(list,tuple)) or not 1<=len(recipients)<=100:
            raise ValueError("Invalid recipients")
        return [self.send_settled(list(names),r,message) for r in recipients]

    def temporary_channel(self, name, handler):
        from contextlib import contextmanager
        @contextmanager
        def scope():
            missing=object()
            previous=self.channels.get(name,missing)
            self.register(name,handler)
            try:
                yield self
            finally:
                if previous is missing:
                    self.channels.pop(name,None)
                else:
                    self.channels[name]=previous
        return scope()

    def clear_channels(self):
        count=len(self.channels)
        self.channels.clear()
        return count


class Factory:
    def __init__(self,model,defaults): self.model=model; self.defaults=defaults
    def state(self,values):
        """Return a derived factory with additional static or callable defaults."""
        from collections.abc import Mapping
        if not callable(values) and not isinstance(values,Mapping):raise TypeError("Expected mapping or state callback")
        from .orm_tools import sync_call
        if not callable(values):
            values=dict(values)
            if any(not isinstance(k,str) for k in values):raise TypeError("Expected string state fields")
        def defaults():
            base=self.raw()
            extra=sync_call(values,dict(base)) if callable(values) else values
            if not isinstance(extra,Mapping) or any(not isinstance(k,str) for k in extra):raise TypeError("Expected state mapping")
            return {**base,**extra}
        return Factory(self.model,defaults)

    def make(self,**overrides):
        from collections.abc import Mapping
        from .orm_tools import sync_call
        defaults=sync_call(self.defaults)
        if not isinstance(defaults,Mapping) or any(not isinstance(key,str) for key in defaults):
            raise TypeError("Expected factory defaults mapping")
        return self.model(**{**defaults,**overrides})
    def create(self,session,**overrides): obj=self.make(**overrides); session.add(obj); session.flush(); return obj

    def make_many(self,count,**overrides):
        if type(count) is not int or not 1<=count<=500:raise ValueError("Invalid factory batch size")
        return [self.make(**overrides) for _ in range(count)]

    def make_sequence(self,states):
        """Create unsaved models using a bounded list of per-item overrides."""
        from collections.abc import Mapping
        if not isinstance(states,(list,tuple)) or not 1<=len(states)<=500:
            raise ValueError("Invalid factory sequence")
        if any(not isinstance(state,Mapping) or any(not isinstance(k,str) for k in state) for state in states):
            raise TypeError("Expected mapping states")
        prepared=tuple(dict(state) for state in states)
        return [self.make(**state) for state in prepared]

    def create_sequence(self,session,states):
        """Persist a validated sequence in the caller's transaction."""
        objects=self.make_sequence(states)
        session.add_all(objects)
        session.flush()
        return objects

    def create_many(self,session,count,**overrides):
        objects=self.make_many(count,**overrides)
        session.add_all(objects)
        session.flush()
        return objects

    def create_sequence_atomic(self,session,states):
        """Flush a fixture sequence within a savepoint; preserve the outer transaction on failure.

        The caller owns the active transaction. As with SQLAlchemy savepoints,
        previously pending changes may be flushed before the savepoint begins.
        """
        from sqlalchemy.orm import Session
        from .orm_tools import savepoint
        if not isinstance(session,Session) or not session.in_transaction():
            raise RuntimeError("Active Session transaction required")
        objects=self.make_sequence(states)
        with savepoint(session):
            session.add_all(objects)
            session.flush()
        return objects

    async def create_sequence_atomic_async(self,session,states):
        from sqlalchemy.ext.asyncio import AsyncSession
        if not isinstance(session,AsyncSession) or not session.in_transaction():
            raise RuntimeError("Active AsyncSession transaction required")
        return await session.run_sync(lambda sync:self.create_sequence_atomic(sync,states))

    def raw(self, **overrides):
        from collections.abc import Mapping
        from .orm_tools import sync_call
        defaults=sync_call(self.defaults)
        if not isinstance(defaults,Mapping) or any(not isinstance(k,str) for k in defaults): raise TypeError('Expected factory defaults mapping')
        return {**defaults,**overrides}

    def raw_many(self,count,**overrides):
        if type(count) is not int or not 1<=count<=500: raise ValueError('Invalid factory batch size')
        return [self.raw(**overrides) for _ in range(count)]

    def raw_sequence(self,states):
        from collections.abc import Mapping
        if not isinstance(states,(list,tuple)) or not 1<=len(states)<=500 or any(not isinstance(state,Mapping) or any(not isinstance(k,str) for k in state) for state in states): raise ValueError('Invalid sequence')
        prepared=tuple(dict(state) for state in states)
        return [self.raw(**state) for state in prepared]

    def when(self,condition,state,otherwise=None):
        if type(condition) is not bool: raise TypeError('Expected boolean condition')
        return self.state(state) if condition else self.state(otherwise) if otherwise is not None else self

    def unless(self,condition,state,otherwise=None):
        if type(condition) is not bool: raise TypeError('Expected boolean condition')
        return self.when(not condition,state,otherwise)

    def without(self,*fields):
        if any(not isinstance(field,str) for field in fields): raise TypeError('Expected field names')
        return Factory(self.model,lambda:{k:v for k,v in self.raw().items() if k not in fields})

    def only(self,*fields):
        if any(not isinstance(field,str) for field in fields): raise TypeError('Expected field names')
        return Factory(self.model,lambda:{k:v for k,v in self.raw().items() if k in fields})

    def transform(self,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        return Factory(self.model,lambda:sync_call(callback,self.raw()))

    def make_repeating(self,count,states):
        if type(count) is not int or not 1<=count<=500 or not isinstance(states,(tuple,list)) or not 1<=len(states)<=500: raise ValueError('Invalid repeated sequence')
        return self.make_sequence([states[i%len(states)] for i in range(count)])

    def create_repeating(self,session,count,states):
        objects=self.make_repeating(count,states)
        session.add_all(objects)
        session.flush()
        return objects




    def raw_indexed(self, count, callback):
        from collections.abc import Mapping
        from .orm_tools import sync_call
        if type(count) is not int or not 1<=count<=500 or not callable(callback):
            raise ValueError("Invalid indexed factory")
        result=[]
        for index in range(count):
            state=sync_call(callback,index)
            if not isinstance(state,Mapping) or any(not isinstance(k,str) for k in state):
                raise ValueError("Invalid indexed state")
            result.append(self.raw(**state))
        return result

    def make_indexed(self, count, callback):
        return [self.model(**row) for row in self.raw_indexed(count,callback)]

    def create_indexed(self, session, count, callback):
        objects=self.make_indexed(count,callback)
        session.add_all(objects)
        session.flush()
        return objects

    def require_fields(self, *fields):
        if not fields or any(not isinstance(k,str) or not k for k in fields):
            raise ValueError("Invalid required fields")
        def validate(row):
            if not set(fields)<=row.keys():
                raise ValueError("Missing required factory fields")
            return row
        return self.transform(validate)

    def validate_with(self, validator):
        from .validation import Validator
        if not isinstance(validator,Validator):
            raise TypeError("Expected Validator")
        return self.transform(validator.validate)

    def map_field(self, field, callback):
        from .orm_tools import sync_call
        if not isinstance(field,str) or not field or not callable(callback):
            raise ValueError("Invalid field mapping")
        def transform(row):
            if field not in row:
                raise KeyError(field)
            return {**row,field:sync_call(callback,row[field])}
        return self.transform(transform)

    def rename_field(self, source, destination):
        if not isinstance(source,str) or not source or not isinstance(destination,str) or not destination or source==destination:
            raise ValueError("Invalid field rename")
        def transform(row):
            if source not in row or destination in row:
                raise ValueError("Invalid factory field rename")
            return {destination if k==source else k:v for k,v in row.items()}
        return self.transform(transform)

    def raw_repeating(self, count, states):
        if type(count) is not int or not 1<=count<=500 or not isinstance(states,(list,tuple)) or not 1<=len(states)<=500:
            raise ValueError("Invalid repeated sequence")
        return self.raw_sequence([states[i%len(states)] for i in range(count)])

    def make_for_each(self, values, callback):
        from .orm_tools import sync_call
        if not isinstance(values,(list,tuple)) or not 1<=len(values)<=500 or not callable(callback):
            raise ValueError("Invalid fixture source")
        prepared=tuple(values)
        return self.make_indexed(len(prepared),lambda i:sync_call(callback,prepared[i]))

    def create_for_each(self, session, values, callback):
        objects=self.make_for_each(values,callback)
        session.add_all(objects)
        session.flush()
        return objects


    async def _persist_async(self,session,objects):
        from sqlalchemy.ext.asyncio import AsyncSession
        if not isinstance(session,AsyncSession) or not session.in_transaction():
            raise RuntimeError("Active AsyncSession transaction required")
        session.add_all(objects)
        await session.flush()
        return objects

    async def create_async(self,session,**overrides):
        objects=await self._persist_async(session,[self.make(**overrides)])
        return objects[0]

    async def create_many_async(self,session,count,**overrides):
        objects=await self._persist_async(session,self.make_many(count,**overrides))
        return objects

    async def create_sequence_async(self,session,states):
        objects=await self._persist_async(session,self.make_sequence(states))
        return objects

    async def create_repeating_async(self,session,count,states):
        objects=await self._persist_async(session,self.make_repeating(count,states))
        return objects

    async def create_indexed_async(self,session,count,callback):
        objects=await self._persist_async(session,self.make_indexed(count,callback))
        return objects

    async def create_for_each_async(self,session,values,callback):
        objects=await self._persist_async(session,self.make_for_each(values,callback))
        return objects

    def raw_for_each(self,values,callback):
        from .orm_tools import sync_call
        if not isinstance(values,(list,tuple)) or not 1<=len(values)<=500 or not callable(callback):
            raise ValueError("Invalid fixture source")
        prepared=tuple(values)
        return self.raw_indexed(len(prepared),lambda i:sync_call(callback,prepared[i]))

    def with_defaults(self,**values):
        return self.state(lambda row:{k:v for k,v in values.items() if k not in row})

    def require_non_null(self,*fields):
        if not fields or any(not isinstance(k,str) or not k for k in fields):
            raise ValueError("Invalid required fields")
        def validate(row):
            if any(row.get(k) is None for k in fields):raise ValueError("Missing non-null field")
            return row
        return self.transform(validate)

    def copy_field(self,source,destination):
        if not isinstance(source,str) or not source or not isinstance(destination,str) or not destination or source==destination:
            raise ValueError("Invalid field copy")
        def transform(row):
            from copy import deepcopy
            if source not in row or destination in row:raise ValueError("Invalid field copy")
            return {**row,destination:deepcopy(row[source])}
        return self.transform(transform)


class Metrics:
    """Bounded local aggregate; no request bodies, tokens or user identifiers stored."""
    def __init__(self,max_routes=1000): self.values={}; self.max_routes=max_routes; self.lock=threading.Lock()
    def record(self,route,method,status,seconds):
        import math
        if type(seconds) not in (int,float) or not 0<=seconds<=1e12 or not math.isfinite(seconds):
            raise ValueError("Invalid metric duration")
        with self.lock:
            key=(route,method,status)
            if key not in self.values and len(self.values)>=self.max_routes: key=('<other>','*',0)
            row=self.values.setdefault(key,[0,0.]); row[0]+=1; row[1]+=seconds
    def snapshot(self):
        with self.lock: return [{'route':k[0],'method':k[1],'status':k[2],'count':v[0],'duration_seconds':v[1]} for k,v in self.values.items()]
    def drain(self):
        """Return and reset the current local interval atomically."""
        with self.lock:
            rows=[{'route':k[0],'method':k[1],'status':k[2],'count':v[0],'duration_seconds':v[1]} for k,v in self.values.items()]
            self.values.clear()
            return rows

    def attach(self,app):
        @app.middleware('http')
        async def measure(request,call_next):
            start=time.monotonic(); status=500
            try:
                response=await call_next(request); status=response.status_code; return response
            finally: self.record(getattr(request.scope.get('route'),'path','<unmatched>'),request.method,status,time.monotonic()-start)

    def request_count(self):
        return sum(row["count"] for row in self.snapshot())

    def status_counts(self):
        from collections import Counter
        result = Counter()
        for row in self.snapshot():
            result[row["status"]] += row["count"]
        return dict(result)

    def method_counts(self):
        from collections import Counter
        result = Counter()
        for row in self.snapshot():
            result[row["method"]] += row["count"]
        return dict(result)

    def route_counts(self):
        from collections import Counter
        result = Counter()
        for row in self.snapshot():
            result[row["route"]] += row["count"]
        return dict(result)

    def mean_duration(self):
        from math import fsum
        rows = self.snapshot()
        count = sum(row["count"] for row in rows)
        return fsum(row["duration_seconds"] for row in rows) / count if count else None

    def server_error_rate(self):
        rows = self.snapshot()
        count = sum(row["count"] for row in rows)
        return sum(row["count"] for row in rows if 500 <= row["status"] <= 599) / count if count else None

    def client_error_rate(self):
        rows = self.snapshot()
        count = sum(row["count"] for row in rows)
        return sum(row["count"] for row in rows if 400 <= row["status"] <= 499) / count if count else None

    def route_report(self, route):
        from math import fsum
        rows = [row for row in self.snapshot() if row["route"] == route]
        count = sum(row["count"] for row in rows)
        return {"count": count, "mean_seconds": fsum(row["duration_seconds"] for row in rows) / count if count else None, "server_errors": sum(row["count"] for row in rows if 500 <= row["status"] <= 599)}

    def top_routes(self, *, limit=10):
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Invalid route limit")
        return tuple(sorted(self.route_counts().items(), key=lambda x: (-x[1], x[0]))[:limit])

    def slo_report(self, *, max_mean_seconds, max_server_error_rate):
        import math
        from math import fsum
        if type(max_mean_seconds) not in (int, float) or not math.isfinite(max_mean_seconds) or max_mean_seconds < 0 or type(max_server_error_rate) not in (int, float) or not 0 <= max_server_error_rate <= 1:
            raise ValueError("Invalid SLO")
        rows = self.snapshot()
        count = sum(row["count"] for row in rows)
        mean = fsum(row["duration_seconds"] for row in rows) / count if count else None
        rate = sum(row["count"] for row in rows if 500 <= row["status"] <= 599) / count if count else None
        return {"count": count, "mean_seconds": mean, "server_error_rate": rate, "within_budget": None if not count else mean <= max_mean_seconds and rate <= max_server_error_rate}


class AsyncEvents:
    def __init__(self): self.listeners={}
    def listen(self,event,callback):
        if not isinstance(event,str) or not event.strip() or not callable(callback):raise ValueError("Expected event name and callback")
        self.listeners.setdefault(event,[]).append(callback)

    def event_names(self):
        return tuple(name for name,callbacks in self.listeners.items() if callbacks)

    def listener_count(self,event):
        return len(self.listeners.get(event,()))

    def has_listeners(self,event):
        return self.listener_count(event)>0

    def listen_once(self,event,callback):
        """Remove a one-shot listener before invoking it, even when it raises."""
        if not callable(callback):raise ValueError("Expected callback")
        fired=False
        async def wrapper(payload):
            nonlocal fired
            if fired:return None
            fired=True
            self.forget(event,wrapper)
            if inspect.iscoroutinefunction(callback):return await callback(payload)
            result=await asyncio.to_thread(callback,payload)
            return await result if inspect.isawaitable(result) else result
        self.listen(event,wrapper)
        return wrapper

    def forget(self,event,callback=None):
        if callback is None:return len(self.listeners.pop(event,()))
        current=self.listeners.get(event,[])
        remaining=[fn for fn in current if fn is not callback]
        if remaining:self.listeners[event]=remaining
        else:self.listeners.pop(event,None)
        return len(current)-len(remaining)

    async def dispatch(self,event,payload=None):
        results=[]
        for fn in tuple(self.listeners.get(event,())):
            if inspect.iscoroutinefunction(fn): results.append(await fn(payload))
            else:
                result=await asyncio.to_thread(fn,payload)
                results.append(await result if inspect.isawaitable(result) else result)
        return results

    def listen_if_missing(self,event,callback):
        if any(fn is callback for fn in self.listeners.get(event,())): return False
        self.listen(event,callback)
        return True

    def listeners_for(self,event):
        return tuple(self.listeners.get(event,()))

    def listener_catalog(self):
        return {name:len(callbacks) for name,callbacks in self.listeners.items() if callbacks}

    def total_listener_count(self):
        return sum(map(len,self.listeners.values()))

    def forget_many(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>100 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names): raise ValueError('Invalid event selection')
        return sum(self.forget(n) for n in names)

    def clear(self):
        count=self.total_listener_count()
        self.listeners.clear()
        return count

    async def dispatch_if(self,condition,event,payload=None):
        if type(condition) is not bool: raise TypeError('Expected boolean condition')
        return await self.dispatch(event,payload) if condition else []

    async def dispatch_many(self,items):
        if not isinstance(items,(tuple,list)) or not 1<=len(items)<=100 or any(not isinstance(item,(tuple,list)) or len(item)!=2 or not isinstance(item[0],str) or not item[0].strip() for item in items): raise ValueError('Invalid event batch')
        return [await self.dispatch(event,payload) for event,payload in items]

    async def dispatch_until(self,event,payload=None):
        for fn in self.listeners_for(event):
            result=await fn(payload) if inspect.iscoroutinefunction(fn) else await asyncio.to_thread(fn,payload)
            if inspect.isawaitable(result): result=await result
            if result is not None: return result
        return None

    async def dispatch_settled(self,event,payload=None):
        results=[]; errors={}
        for index,fn in enumerate(self.listeners_for(event)):
            try:
                result=await fn(payload) if inspect.iscoroutinefunction(fn) else await asyncio.to_thread(fn,payload)
                if inspect.isawaitable(result): result=await result
                results.append((index,result))
            except Exception as exc: errors[index]=exc
        return {'results':results,'errors':errors}


    def listen_many(self,event,callbacks):
        if not isinstance(callbacks,(list,tuple)) or not 1<=len(callbacks)<=100 or any(not callable(fn) for fn in callbacks):
            raise ValueError("Invalid callback selection")
        for fn in callbacks:
            self.listen(event,fn)
        return len(callbacks)

    def prepend_listener(self,event,callback):
        self.listen(event,callback)
        self.listeners[event].insert(0,self.listeners[event].pop())
        return callback

    def event_names_under(self,prefix):
        if not isinstance(prefix,str) or not prefix:
            raise ValueError("Invalid prefix")
        return tuple(name for name in self.event_names() if name.startswith(prefix))

    def forget_listener(self,callback):
        if not callable(callback):
            raise TypeError("Expected callback")
        return sum(self.forget(event,callback) for event in self.event_names())

    def subscribe(self,event,callback):
        from contextlib import asynccontextmanager
        @asynccontextmanager
        async def scope():
            if not callable(callback):
                raise TypeError("Expected callback")
            async def wrapped(payload):
                if inspect.iscoroutinefunction(callback):
                    return await callback(payload)
                result=await asyncio.to_thread(callback,payload)
                return await result if inspect.isawaitable(result) else result
            self.listen(event,wrapped)
            try:
                yield wrapped
            finally:
                self.forget(event,wrapped)
        return scope()

    async def dispatch_required(self,event,payload=None):
        if not self.has_listeners(event):
            raise LookupError("No listeners registered")
        return await self.dispatch(event,payload)

    async def dispatch_timeout(self,event,payload=None,*,seconds):
        import math
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=3600:
            raise ValueError("Invalid timeout")
        return await asyncio.wait_for(self.dispatch(event,payload),timeout=seconds)

    async def dispatch_parallel(self,event,payload=None,*,concurrency=4):
        if type(concurrency) is not int or not 1<=concurrency<=32:
            raise ValueError("Invalid concurrency")
        callbacks=self.listeners_for(event)
        if len(callbacks)>1000:
            raise ValueError("Listener budget exceeded")
        semaphore=asyncio.Semaphore(concurrency)
        async def invoke(fn):
            async with semaphore:
                if inspect.iscoroutinefunction(fn):
                    return await fn(payload)
                result=await asyncio.to_thread(fn,payload)
                return await result if inspect.isawaitable(result) else result
        tasks=[asyncio.create_task(invoke(fn)) for fn in callbacks]
        try:
            return await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)

    async def dispatch_filtered(self,event,payload=None,*,predicate):
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected predicate")
        result=[]
        for fn in self.listeners_for(event):
            if sync_call(predicate,fn) is not True:
                continue
            value=await fn(payload) if inspect.iscoroutinefunction(fn) else await asyncio.to_thread(fn,payload)
            result.append(await value if inspect.isawaitable(value) else value)
        return result

    async def dispatch_until_false(self,event,payload=None):
        for fn in self.listeners_for(event):
            value=await fn(payload) if inspect.iscoroutinefunction(fn) else await asyncio.to_thread(fn,payload)
            if inspect.isawaitable(value):
                value=await value
            if value is False:
                return False
        return True


def discover_providers(*,allowlist):
    """Explicit opt-in only: importing a package executes trusted installed code."""
    providers=[]
    for ep in entry_points(group='pyweb.providers'):
        if ep.name in allowlist:
            provider=ep.load()()
            if not isinstance(provider,ServiceProvider): raise TypeError('Expected ServiceProvider')
            providers.append(provider)
    return providers
