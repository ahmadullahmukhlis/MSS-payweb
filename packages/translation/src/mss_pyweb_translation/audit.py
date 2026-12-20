"""Audit explicitly selected locale catalogs without exporting translations."""
from pyweb.localization import Translator

def audit_catalogs(translator,locales,*,reference=None,allow_extra=False):
    if not isinstance(translator,Translator):raise TypeError("Translator required")
    if not isinstance(locales,(list,tuple)) or not 1<=len(locales)<=64 or type(allow_extra) is not bool:
        raise ValueError("Invalid catalog audit policy")
    names=[translator._locale(name) for name in locales]
    if len(set(names))!=len(names):raise ValueError("Duplicate locale")
    reference=translator.fallback if reference is None else translator._locale(reference)
    if reference not in translator.available_locales():raise ValueError("Reference catalog missing")
    reports={}
    for name in sorted(names):
        coverage=translator.coverage(name,reference=reference)
        mismatches=translator.parameter_mismatches(name,reference=reference)
        exists=name in translator.available_locales()
        ready=exists and not coverage["missing"] and not mismatches and (allow_extra or not coverage["extra"])
        reports[name]={**coverage,"exists":exists,"parameter_mismatches":mismatches,"ready":ready}
    return {"reference":reference,"ready":all(row["ready"] for row in reports.values()),"locales":reports}
