"""Localized, typed email bundles with a single locale per complete message."""
from dataclasses import dataclass
from types import MappingProxyType
import hashlib
import json
import re
from .mail_template_context import context_template_fields,context_render_text,context_render_html,context_render_subject
from .mail_multipart_composer import compose_recipients,mail_message_bytes
from .notification_locale_selection import locale_key,resolve_locale_preferences
from .notification_template_context_contract import context_contract,context_validate,context_contract_document
from .orm_tools import sync_call

@dataclass(frozen=True)
class MailBundle:
    subject:str
    text:str
    html:str|None=None

class MailBundleCatalog:
    """Templates are trusted application source; context is typed scalar data.

    HTML interpolation escapes text/attributes, but is not URL sanitization.
    Keep dynamic values out of script, style and unvalidated URL contexts.
    """
    def __init__(self,bundles,contracts,*,fallback="en",maximum=65536):
        if type(maximum) is not int or not 1<=maximum<=1048576:
            raise ValueError("Invalid message budget")
        if not isinstance(bundles,dict) or not 1<=len(bundles)<=1000 or not isinstance(contracts,dict):
            raise ValueError("Invalid bundle inventory")
        fallback=locale_key(fallback)
        rows={};schemas={}
        for name,fields in contracts.items():
            if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}",name):
                raise ValueError("Invalid bundle name")
            schemas[name]=MappingProxyType(context_contract(fields))
        for key,bundle in bundles.items():
            if not isinstance(key,tuple) or len(key)!=2 or key[0] not in schemas or not isinstance(bundle,MailBundle):
                raise ValueError("Invalid bundle")
            name,locale=key;locale=locale_key(locale)
            if (name,locale) in rows:raise ValueError("Duplicate bundle locale")
            fields=set()
            for part in (bundle.subject,bundle.text,bundle.html):
                if part is None and bundle.html is None:continue
                if not isinstance(part,str) or not part or len(part.encode())>65536:
                    raise ValueError("Invalid bundle source")
                fields.update(context_template_fields(part))
            if not isinstance(bundle.subject,str) or not bundle.subject or not isinstance(bundle.text,str) or not bundle.text:
                raise ValueError("Subject and text are required")
            if not fields<=schemas[name].keys():raise ValueError("Undeclared template field")
            # Flat placeholders always require a value when rendered.
            if any(not schemas[name][k].required for k in fields):raise ValueError("Referenced field must be required")
            rows[name,locale]=bundle
        if any((n,fallback) not in rows for n in schemas):raise ValueError("Missing fallback bundle")
        self._bundles=MappingProxyType(rows);self._contracts=MappingProxyType(schemas)
        self.fallback=fallback;self.maximum=maximum

    def names(self):return tuple(sorted(self._contracts))

    def locales(self,name):
        if name not in self._contracts:raise KeyError(name)
        return tuple(sorted(l for n,l in self._bundles if n==name))

    def resolve(self,name,preferences=()):
        return resolve_locale_preferences(preferences,self.locales(name),default=self.fallback)

    def schema(self,name):
        return context_contract_document(dict(self._contracts[name]))

    def coverage(self,locale):
        locale=locale_key(locale)
        return {"locale":locale,"present":tuple(n for n in self.names() if (n,locale) in self._bundles),
                "missing":tuple(n for n in self.names() if (n,locale) not in self._bundles)}

    def require_complete(self,locales):
        if not isinstance(locales,(list,tuple)) or not 1<=len(locales)<=64:
            raise ValueError("Invalid release locales")
        keys=tuple(locale_key(l) for l in locales)
        if len(set(keys))!=len(keys):raise ValueError("Duplicate locale")
        reports={l:self.coverage(l) for l in keys}
        if any(v["missing"] for v in reports.values()):raise ValueError("Incomplete message bundles")
        return reports

    def digest(self):
        rows=[(n,l,b.subject,b.text,b.html) for (n,l),b in sorted(self._bundles.items())]
        raw=json.dumps({"bundles":rows,"schemas":{n:self.schema(n) for n in self.names()},
                        "fallback":self.fallback,"maximum":self.maximum},sort_keys=True,ensure_ascii=False,separators=(",",":"))
        return hashlib.sha256(raw.encode()).hexdigest()

    def render(self,name,context,*,preferences=(),exact_locale=None):
        locale=self.resolve(name,preferences) if exact_locale is None else locale_key(exact_locale)
        bundle=self._bundles[name,locale]
        values=context_validate(context,dict(self._contracts[name]))
        subject=context_render_subject(bundle.subject,values)
        text=context_render_text(bundle.text,values,max_bytes=self.maximum)
        html=None if bundle.html is None else context_render_html(bundle.html,values,max_bytes=self.maximum)
        size=sum(len(v.encode()) for v in (subject,text,html) if v is not None)
        if size>self.maximum:raise ValueError("Message exceeds budget")
        return {"locale":locale,"subject":subject,"text":text,"html":html,"bytes":size}

    def compose(self,name,context,*,sender,recipients,preferences=(),exact_locale=None,cc=(),reply_to=None,wire_maximum=1048576):
        row=self.render(name,context,preferences=preferences,exact_locale=exact_locale)
        message=compose_recipients(sender,recipients,row["subject"],row["text"],html=row["html"],cc=cc,reply_to=reply_to)
        mail_message_bytes(message,maximum=wire_maximum)
        return message

    def render_batch(self,entries,*,actor,authorize,max_total=1048576):
        if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100 or type(max_total) is not int or not 1<=max_total<=16777216:
            raise ValueError("Invalid render batch")
        if actor is None or not callable(authorize):raise PermissionError("Rendering denied")
        plans=[]
        for row in entries:
            if not isinstance(row,dict) or set(row)!={"name","preferences","context"}:
                raise ValueError("Invalid entry")
            name=row["name"];locale=self.resolve(name,row["preferences"])
            values=context_validate(row["context"],dict(self._contracts[name]))
            plans.append((name,locale,values))
        for name,locale,_ in plans:
            if sync_call(authorize,actor,name,locale) is not True:raise PermissionError("Rendering denied")
        results=[];total=0
        for name,locale,values in plans:
            result=self.render(name,values,exact_locale=locale);total+=result["bytes"]
            if total>max_total:raise ValueError("Batch output exceeds budget")
            results.append(result)
        return tuple(results)
