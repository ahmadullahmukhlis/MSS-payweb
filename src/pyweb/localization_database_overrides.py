"""Opt-in database-backed translation overrides of trusted file catalogs."""
from types import MappingProxyType
import re

from sqlalchemy import String, Text, select, delete, update
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model
from .localization import Translator, _PARAMETER
from .orm_tools import sync_call


class TranslationOverride(Model):
    __tablename__ = "pyweb_translation_overrides"
    locale: Mapped[str] = mapped_column(String(128),primary_key=True)
    key: Mapped[str] = mapped_column(String(255),primary_key=True)
    message: Mapped[str] = mapped_column(Text,nullable=False)


def _key(key):
    if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,255}",key):
        raise ValueError("Invalid translation key")
    return key


class LocaleSnapshot(Translator):
    """Uses the standard translation and plural APIs over fixed catalogs."""
    def __init__(self, catalogs, fallback):
        super().__init__(fallback=fallback)
        self._catalogs=MappingProxyType({k:MappingProxyType(dict(v)) for k,v in catalogs.items()})

    def catalog(self,locale):
        return self._catalogs.get(self._locale(locale),MappingProxyType({}))

    def available_locales(self):
        return sorted(self._catalogs)


class DatabaseTranslations:
    def __init__(self,db,translator,*,max_entries=10000,max_message_bytes=8192):
        if not isinstance(translator,Translator):
            raise TypeError("Expected file translator")
        if (type(max_entries) is not int or not 1<=max_entries<=100000
                or type(max_message_bytes) is not int or not 1<=max_message_bytes<=65536):
            raise ValueError("Invalid override budget")
        self.db,self.translator=db,translator
        self.max_entries,self.max_message_bytes=max_entries,max_message_bytes

    def _authorize(self,actor,authorize,locale,key,action):
        if actor is None or not callable(authorize) or sync_call(authorize,actor,locale,key,action) is not True:
            raise PermissionError("Translation override denied")

    def set_many(self,locale,entries,*,actor,authorize):
        locale=self.translator._locale(locale)
        if not isinstance(entries,dict) or not 1<=len(entries)<=100:
            raise ValueError("Invalid override batch")
        checked={}
        reference=self.translator.effective_catalog(locale)
        for key,message in entries.items():
            _key(key)
            if key not in reference:
                raise ValueError("Override must target an existing translation")
            if not isinstance(message,str) or len(message)>self.max_message_bytes or len(message.encode("utf-8"))>self.max_message_bytes:
                raise ValueError("Invalid translation message")
            if set(_PARAMETER.findall(message))!=set(_PARAMETER.findall(reference[key])):
                raise ValueError("Translation placeholder mismatch")
            self._authorize(actor,authorize,locale,key,"set")
            checked[key]=message
        with self.db.transaction() as session:
            for key,message in checked.items():
                session.merge(TranslationOverride(locale=locale,key=key,message=message))
        return len(checked)

    def remove(self,locale,key,*,actor,authorize):
        locale=self.translator._locale(locale)
        _key(key)
        self._authorize(actor,authorize,locale,key,"remove")
        with self.db.transaction() as session:
            return session.execute(delete(TranslationOverride).where(
                TranslationOverride.locale==locale,TranslationOverride.key==key)).rowcount==1

    def snapshot(self,locale):
        locale=self.translator._locale(locale)
        chain=tuple(dict.fromkeys((locale,locale.split("-")[0],self.translator.fallback)))
        with self.translator._lock:
            catalogs={name:dict(self.translator.catalog(name)) for name in chain}
        with self.db.transaction() as session:
            rows=session.execute(select(TranslationOverride.locale,TranslationOverride.key,TranslationOverride.message)
                                 .where(TranslationOverride.locale.in_(chain))
                                 .limit(self.max_entries+1)).all()
        if len(rows)>self.max_entries:
            raise ValueError("Translation override budget exceeded")
        total=0
        base_catalogs={name:dict(values) for name,values in catalogs.items()}
        for name,key,message in rows:
            # Revalidate against the current base catalog. A stale override
            # must not silently resurrect a removed key or broken placeholder.
            candidates=tuple(dict.fromkeys((name,name.split("-")[0],self.translator.fallback)))
            original=next((base_catalogs[n][key] for n in candidates if n in base_catalogs and key in base_catalogs[n]),None)
            if original is None or set(_PARAMETER.findall(original))!=set(_PARAMETER.findall(message)):
                raise ValueError("Stale translation override")
            size=len(message.encode("utf-8"))
            total+=size
            if size>self.max_message_bytes or total>4194304:
                raise ValueError("Translation override budget exceeded")
            catalogs[name][key]=message
        return LocaleSnapshot(catalogs,self.translator.fallback)


    def inventory(self,locale,keys,*,actor,authorize):
        locale=self.translator._locale(locale)
        if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=100:
            raise ValueError("Invalid override inventory")
        keys=tuple(_key(key) for key in keys)
        if len(set(keys))!=len(keys):raise ValueError("Duplicate override key")
        for key in keys:self._authorize(actor,authorize,locale,key,"read")
        with self.db.transaction() as session:
            rows=session.execute(select(TranslationOverride.key,TranslationOverride.message)
                .where(TranslationOverride.locale==locale,TranslationOverride.key.in_(keys)))
            found=dict(rows.all())
        return {key:found.get(key) for key in keys}

    def _locale_batches(self,entries):
        if not isinstance(entries,dict) or not 1<=len(entries)<=32:raise ValueError("Invalid locale inventory")
        rows={}
        for locale,items in entries.items():
            locale=self.translator._locale(locale)
            if locale in rows:raise ValueError("Duplicate normalized locale")
            rows[locale]=items
        return rows

    def _transition_plan(self,changes):
        rows=self._locale_batches(changes)
        plan=[]
        with self.translator._lock:
            for locale,entries in rows.items():
                if not isinstance(entries,dict) or not 1<=len(entries)<=100:raise ValueError("Invalid override transitions")
                reference=self.translator.effective_catalog(locale)
                for key,pair in entries.items():
                    _key(key)
                    if not isinstance(pair,(tuple,list)) or len(pair)!=2:raise ValueError("Expected old and new message")
                    expected,replacement=pair
                    if expected is None and replacement is None:raise ValueError("Empty override transition")
                    for value in pair:
                        if value is not None and (not isinstance(value,str) or len(value.encode("utf-8"))>self.max_message_bytes):
                            raise ValueError("Invalid translation message")
                    if replacement is not None and (key not in reference or set(_PARAMETER.findall(replacement))!=set(_PARAMETER.findall(reference[key]))):
                        raise ValueError("Invalid translation replacement")
                    plan.append((locale,key,expected,replacement))
                    if len(plan)>400:raise ValueError("Override transition budget exceeded")
        return tuple(sorted(plan))

    def _apply_plan(self,plan):
        table=TranslationOverride.__table__
        with self.db.transaction() as session:
            dialect=session.get_bind(mapper=TranslationOverride).dialect.name
            if dialect=="sqlite":
                from sqlalchemy.dialects.sqlite import insert
            elif dialect=="postgresql":
                from sqlalchemy.dialects.postgresql import insert
            else:raise ValueError("Unsupported override database")
            for locale,key,expected,replacement in plan:
                criteria=(table.c.locale==locale,table.c.key==key)
                if expected is None:
                    stmt=insert(table).values(locale=locale,key=key,message=replacement).on_conflict_do_nothing(index_elements=[table.c.locale,table.c.key])
                elif replacement is None:
                    stmt=delete(table).where(*criteria,table.c.message==expected)
                else:
                    stmt=update(table).where(*criteria,table.c.message==expected).values(message=replacement)
                if session.execute(stmt).rowcount!=1:raise OverrideConflict("Translation override changed")
        return len(plan)

    def compare_locales(self,changes,*,actor,authorize):
        """Atomically apply a bounded multi-language release.

        All input and permissions are checked before writes. File catalogs
        are a process-local snapshot, not part of the database transaction.
        """
        plan=self._transition_plan(changes)
        for locale,key,_,replacement in plan:
            self._authorize(actor,authorize,locale,key,"remove" if replacement is None else "set")
        return self._apply_plan(plan)

    def compare_many(self,locale,changes,*,actor,authorize):
        return self.compare_locales({self.translator._locale(locale):changes},actor=actor,authorize=authorize)

    def inventory_locales(self,selections,*,actor,authorize):
        from sqlalchemy import tuple_
        rows=self._locale_batches(selections)
        pairs=[]
        for locale,keys in rows.items():
            if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=100:raise ValueError("Invalid override inventory")
            keys=tuple(_key(k) for k in keys)
            if len(set(keys))!=len(keys):raise ValueError("Duplicate override key")
            pairs.extend((locale,k) for k in keys)
        if len(pairs)>400:raise ValueError("Override inventory budget exceeded")
        for locale,key in pairs:self._authorize(actor,authorize,locale,key,"read")
        t=TranslationOverride
        with self.db.transaction() as session:
            found={(l,k):v for l,k,v in session.execute(select(t.locale,t.key,t.message).where(tuple_(t.locale,t.key).in_(pairs))).all()}
        result={l:{} for l in rows}
        for l,k in pairs:result[l][k]=found.get((l,k))
        return result

    def preview_locales(self,changes,*,actor,authorize):
        """Report current matches and operation counts, without message values."""
        plan=self._transition_plan(changes)
        selections={}
        for locale,key,_,replacement in plan:
            self._authorize(actor,authorize,locale,key,"remove" if replacement is None else "set")
            selections.setdefault(locale,[]).append(key)
        current=self.inventory_locales(selections,actor=actor,authorize=authorize)
        result={}
        for locale,key,expected,replacement in plan:
            row=result.setdefault(locale,{"insert":0,"update":0,"remove":0,"conflicts":[]})
            action="insert" if expected is None else "remove" if replacement is None else "update"
            row[action]+=1
            if current[locale][key]!=expected:row["conflicts"].append(key)
        return {"ready":not any(v["conflicts"] for v in result.values()),"locales":result,"total":len(plan)}

    def snapshots(self,locales):
        """Load the exact union of fallback catalogs with one override query.

        The returned per-locale translators cannot see unrelated requested
        languages. The SQL read is one statement; file and DB changes do not
        share an atomic transaction.
        """
        names=self.translator._selected_locales(locales)
        if not names or len(names)>32:raise ValueError("Invalid snapshot selection")
        chains={name:self.translator.fallback_chain(name) for name in names}
        union=tuple(dict.fromkeys(n for chain in chains.values() for n in chain))
        with self.translator._lock:
            base={n:dict(self.translator.catalog(n)) for n in union}
        catalogs={n:dict(v) for n,v in base.items()}
        t=TranslationOverride
        with self.db.transaction() as session:
            rows=session.execute(select(t.locale,t.key,t.message).where(t.locale.in_(union)).limit(self.max_entries+1)).all()
        if len(rows)>self.max_entries:raise ValueError("Translation override budget exceeded")
        total=0
        for name,key,message in rows:
            candidates=self.translator.fallback_chain(name)
            original=next((base[n][key] for n in candidates if n in base and key in base[n]),None)
            if original is None or set(_PARAMETER.findall(original))!=set(_PARAMETER.findall(message)):raise ValueError("Stale translation override")
            size=len(message.encode("utf-8"));total+=size
            if size>self.max_message_bytes or total>4194304:raise ValueError("Translation override budget exceeded")
            catalogs[name][key]=message
        return {name:LocaleSnapshot({n:catalogs[n] for n in chain},self.translator.fallback) for name,chain in chains.items()}


class OverrideConflict(RuntimeError):
    """A compare-and-set transition did not match stored state."""
