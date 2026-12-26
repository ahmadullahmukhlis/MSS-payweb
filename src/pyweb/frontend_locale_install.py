"""Opt-in, explicit public translation catalog publication."""
from dataclasses import dataclass
from pathlib import Path
import os
import stat
from .frontend_locale_catalog_endpoint import validate_locale,validate_catalog,versioned_catalog_router
from .http_json_body_strict import decode_strict_json

@dataclass(frozen=True)
class FrontendLocaleSettings:
    locales:tuple
    default:str="en"
    directory:str="lang/frontend"

    def __post_init__(self):
        if type(self.locales) is not tuple or not 1<=len(self.locales)<=50 or len(set(self.locales))!=len(self.locales):
            raise ValueError("Invalid frontend locales")
        for locale in self.locales:validate_locale(locale)
        if self.default not in self.locales:raise ValueError("Default locale is not configured")
        if not isinstance(self.directory,str) or not self.directory or len(self.directory)>4096 or "\x00" in self.directory:
            raise ValueError("Invalid public locale directory")

    @classmethod
    def from_env(cls,environ=None):
        env=os.environ if environ is None else environ
        value=env.get("PYWEB_FRONTEND_LOCALES","")
        if value=="":return None
        if not isinstance(value,str) or len(value)>1024:raise ValueError("Invalid frontend locale inventory")
        return cls(tuple(value.split(",")),env.get("PYWEB_FRONTEND_DEFAULT_LOCALE","en"),env.get("PYWEB_FRONTEND_LOCALE_DIRECTORY","lang/frontend"))

    def load(self):
        root=Path(self.directory)
        if not root.is_dir():raise ValueError("Public locale directory unavailable")
        result={}
        for locale in self.locales:
            path=root/(locale+".json")
            # Public catalogs are explicitly selected; do not follow symlinked files.
            fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
            with os.fdopen(fd,"rb") as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):raise ValueError("Invalid public locale file")
                raw=stream.read(262145)
            result[locale]=validate_catalog(decode_strict_json(raw,max_bytes=262144,max_depth=2,max_nodes=20001))
        return result

def install_frontend_locales(app,settings,*,prefix="/api"):
    if not isinstance(settings,FrontendLocaleSettings):raise TypeError("Expected frontend locale settings")
    import re
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):raise ValueError("Invalid locale API prefix")
    config=(settings,prefix)
    previous=getattr(app.state,"mss_frontend_locales",None)
    if previous is not None:
        if previous!=config:raise ValueError("Frontend locale configuration changed")
        return False
    router=versioned_catalog_router(settings.load(),default=settings.default)
    app.include_router(router,prefix=prefix)
    app.state.mss_frontend_locales=config
    return True

def install_frontend_locales_from_env(app,*,environ=None,prefix="/api"):
    settings=FrontendLocaleSettings.from_env(environ)
    if settings is None:return False
    return install_frontend_locales(app,settings,prefix=prefix)
