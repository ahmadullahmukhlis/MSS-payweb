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

    def compare_many(self,locale,changes,*,actor,authorize):
        """Apply all expected/replacement pairs or roll back on conflict.

        None means absent or remove. The reference catalog is a file snapshot,
        not a transaction shared with the database. SQLite/PostgreSQL only.
        """
        locale=self.translator._locale(locale)
        if not isinstance(changes,dict) or not 1<=len(changes)<=100:
            raise ValueError("Invalid override transitions")
        reference=self.translator.effective_catalog(locale)
        plan=[]
        for key,pair in changes.items():
            _key(key)
            if not isinstance(pair,(tuple,list)) or len(pair)!=2:
                raise ValueError("Expected old and new message")
            expected,replacement=pair
            if expected is None and replacement is None:
                raise ValueError("Empty override transition")
            for value in pair:
                if value is not None and (not isinstance(value,str)
                    or len(value)>self.max_message_bytes or len(value.encode("utf-8"))>self.max_message_bytes):
                    raise ValueError("Invalid translation message")
            if replacement is not None and (key not in reference or
                    set(_PARAMETER.findall(replacement))!=set(_PARAMETER.findall(reference[key]))):
                raise ValueError("Invalid translation replacement")
            plan.append((key,expected,replacement))
        for key,_,replacement in plan:
            self._authorize(actor,authorize,locale,key,"remove" if replacement is None else "set")
        table=TranslationOverride.__table__
        with self.db.transaction() as session:
            dialect=session.get_bind(mapper=TranslationOverride).dialect.name
            if dialect=="sqlite":
                from sqlalchemy.dialects.sqlite import insert
            elif dialect=="postgresql":
                from sqlalchemy.dialects.postgresql import insert
            else:
                raise ValueError("Unsupported override database")
            for key,expected,replacement in sorted(plan):
                criteria=(table.c.locale==locale,table.c.key==key)
                if expected is None:
                    stmt=insert(table).values(locale=locale,key=key,message=replacement).on_conflict_do_nothing(
                        index_elements=[table.c.locale,table.c.key])
                elif replacement is None:
                    stmt=delete(table).where(*criteria,table.c.message==expected)
                else:
                    stmt=update(table).where(*criteria,table.c.message==expected).values(message=replacement)
                if session.execute(stmt).rowcount!=1:
                    raise OverrideConflict("Translation override changed")
        return len(plan)


class OverrideConflict(RuntimeError):
    """A compare-and-set transition did not match stored state."""
