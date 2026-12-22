"""Read-only environment diagnostics; never print configuration values."""
import os
import stat
from pathlib import Path
from dotenv import dotenv_values
from sqlalchemy.engine import make_url
from cryptography.fernet import Fernet
from .cli_release_dashboard import show_release_report

def environment_checks(root=".", *, environ=None):
    root=Path(root)
    environ=os.environ if environ is None else environ
    issues=[]
    def add(level,code,message):
        issues.append({"level":level,"code":code,"message":message})
    path=root/".env"
    values={}
    try:
        metadata=path.lstat()
        if not stat.S_ISREG(metadata.st_mode):
            add("error","env_file","Environment file must be a regular file, not a symbolic link")
        elif metadata.st_size>1048576:
            add("error","env_size","Environment file exceeds the diagnostic size limit")
        else:
            if metadata.st_mode & 0o077:
                add("warning","env_permissions","Restrict environment file permissions to the owner")
            try:
                values=dotenv_values(path,interpolate=False)
            except (OSError,UnicodeError,ValueError):
                add("error","env_read","Unable to read environment file")
    except FileNotFoundError:
        add("warning","env_missing","No local environment file; process variables may supply configuration")
    except OSError:
        add("error","env_read","Unable to inspect environment file")
    values.update(environ)
    for key in ("APP_NAME","APP_ENV","APP_DEBUG","DATABASE_URL","APP_KEY"):
        if not isinstance(values.get(key),str) or not values[key].strip():
            add("error","missing_"+key.lower(),"Set "+key)
    debug=values.get("APP_DEBUG")
    if isinstance(debug,str) and debug.strip() and debug.strip().lower() not in ("true","false","1","0"):
        add("error","app_debug","APP_DEBUG must be true, false, 1 or 0")
    key=values.get("APP_KEY")
    if isinstance(key,str) and key.strip():
        try:Fernet(key.encode())
        except (ValueError,TypeError):add("error","app_key","APP_KEY is not a valid Fernet key")
    url=values.get("DATABASE_URL")
    if isinstance(url,str) and url.strip():
        try:make_url(url)
        except Exception:add("error","database_url","DATABASE_URL is not a valid SQLAlchemy URL")
    for provider in ("GOOGLE","GITHUB"):
        keys=[provider+"_OAUTH_"+name for name in ("CLIENT_ID","CLIENT_SECRET","CALLBACK")]
        present=[bool(values.get(name)) for name in keys]
        if any(present) and not all(present):
            add("error",provider.lower()+"_oauth","Complete all "+provider+" OAuth settings or leave them unset")
    if values.get("APP_ENV")=="production" and isinstance(debug,str) and debug.strip().lower() in ("true","1"):
        add("error","production_debug","Disable APP_DEBUG in production")
    return issues

def show_environment_report(root=".",*,as_json=False,strict=False,color_mode=None,stream=None):
    return show_release_report(environment_checks(root),strict=strict,as_json=as_json,color_mode=color_mode,stream=stream,title="MSS PayWeb · Environment diagnostics")


def issue_summary(issues):
    from collections import Counter
    return dict(Counter(issue['level'] for issue in issues))


def issue_codes(issues,*,level=None):
    return tuple(issue['code'] for issue in issues if level is None or issue['level']==level)


def environment_status(root='.',*,environ=None):
    issues=environment_checks(root,environ=environ)
    return {'ready':not any(i['level']=='error' for i in issues),'counts':issue_summary(issues),'issues':issues}


def require_environment(root='.',*,environ=None,strict=False):
    if type(strict) is not bool: raise ValueError('Invalid strict flag')
    status=environment_status(root,environ=environ)
    if not status['ready'] or strict and status['issues']: raise RuntimeError('Environment diagnostics failed')
    return status


def missing_settings(issues):
    return tuple(code.removeprefix('missing_').upper() for code in issue_codes(issues,level='error') if code.startswith('missing_'))


def environment_exit_code(issues,*,strict=False):
    if type(strict) is not bool: raise ValueError('Invalid strict flag')
    return int(any(i['level']=='error' or strict and i['level']=='warning' for i in issues))


def environment_public_report(issues):
    return {'counts':issue_summary(issues),'codes':issue_codes(issues),'exit_code':environment_exit_code(issues)}


def environment_issue_changes(previous,current):
    before,after=set(issue_codes(previous)),set(issue_codes(current))
    return {'resolved':tuple(sorted(before-after)),'introduced':tuple(sorted(after-before))}


def environment_required_presence(environ,names):
    from itertools import islice
    names=tuple(islice(names,1001))
    if len(names)>1000 or any(not isinstance(n,str) or not n for n in names): raise ValueError('Invalid setting names')
    return {n:isinstance(environ.get(n),str) and bool(environ[n].strip()) for n in names}


def environment_json_summary(root='.',*,environ=None):
    import json
    return json.dumps(environment_public_report(environment_checks(root,environ=environ)),sort_keys=True)

def environment_name_policy(names):
    import re
    from itertools import islice
    if isinstance(names,(str,bytes)):raise ValueError("Expected names")
    rows=tuple(islice(names,1001))
    if len(rows)>1000 or any(not isinstance(v,str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]{0,127}",v) for v in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid variable names")
    return rows

def environment_group_presence(environ,groups):
    if not isinstance(groups,dict) or len(groups)>100:raise ValueError("Invalid groups")
    return {group:environment_required_presence(environ,environment_name_policy(names)) for group,names in groups.items()}

def environment_group_issues(environ,groups):
    rows=environment_group_presence(environ,groups)
    return tuple(group for group,values in rows.items() if any(values.values()) and not all(values.values()))

def environment_forbidden_presence(environ,names):
    return tuple(k for k,v in environment_required_presence(environ,environment_name_policy(names)).items() if v)

def environment_boolean_status(environ,names):
    return {k:environ.get(k,"").strip().lower() in ("true","false","0","1") if isinstance(environ.get(k),str) else False for k in environment_name_policy(names)}

def environment_contract_report(environ,*,required=(),forbidden=(),groups=None,booleans=()):
    return {"missing":tuple(k for k,v in environment_required_presence(environ,environment_name_policy(required)).items() if not v),"forbidden":environment_forbidden_presence(environ,forbidden),"incomplete_groups":environment_group_issues(environ,groups or {}),"invalid_booleans":tuple(k for k,v in environment_boolean_status(environ,booleans).items() if not v)}

def environment_contract_ready(report):
    return not any(report.values())

def require_environment_contract(environ,**policy):
    report=environment_contract_report(environ,**policy)
    if not environment_contract_ready(report):raise RuntimeError("Deployment configuration contract failed")
    return report

def environment_contract_changes(before,after,**policy):
    a,b=environment_contract_report(before,**policy),environment_contract_report(after,**policy)
    return {k:{"resolved":tuple(sorted(set(a[k])-set(b[k]))),"introduced":tuple(sorted(set(b[k])-set(a[k])))} for k in a}

def environment_contract_json(environ,**policy):
    import json
    return json.dumps(environment_contract_report(environ,**policy),sort_keys=True)

def feature_requirements(groups):
    if not isinstance(groups,dict) or len(groups)>100:
        raise ValueError("invalid feature groups")
    result={}
    for name,keys in groups.items():
        if not isinstance(name,str) or not name or isinstance(keys,str):
            raise ValueError("invalid group")
        keys=tuple(keys)
        if len(keys)>100 or any(not isinstance(k,str) or not k or not k.replace("_","").isalnum() for k in keys):
            raise ValueError("invalid setting names")
        result[name]=tuple(dict.fromkeys(keys))
    return result

def feature_setting_present(environ,key):
    value=environ.get(key)
    return isinstance(value,str) and bool(value.strip())

def feature_missing_settings(environ,keys):
    return tuple(k for k in dict.fromkeys(keys) if not feature_setting_present(environ,k))

def feature_environment_report(environ,groups):
    return {name:{"ready":not missing,"missing":missing} for name,keys in feature_requirements(groups).items() for missing in [feature_missing_settings(environ,keys)]}

def feature_environment_ready(environ,groups):
    return all(item["ready"] for item in feature_environment_report(environ,groups).values())

def require_feature_environment(environ,groups):
    report=feature_environment_report(environ,groups)
    if not all(item["ready"] for item in report.values()):
        raise ValueError("required feature settings missing")
    return report

def feature_environment_summary(environ,groups):
    report=feature_environment_report(environ,groups)
    return {"ready":sum(v["ready"] for v in report.values()),"total":len(report),"blocked":tuple(k for k,v in report.items() if not v["ready"])}

def feature_environment_changes(before,after,groups):
    old=feature_environment_report(before,groups)
    new=feature_environment_report(after,groups)
    return {k:{"added":tuple(x for x in old[k]["missing"] if x not in new[k]["missing"]),"removed":tuple(x for x in new[k]["missing"] if x not in old[k]["missing"])} for k in old}

def feature_required_setting_names(groups):
    return tuple(sorted({k for keys in feature_requirements(groups).values() for k in keys}))

def feature_environment_json(environ,groups):
    import json
    return json.dumps(feature_environment_report(environ,groups),sort_keys=True)
