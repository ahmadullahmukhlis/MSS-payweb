def _version(value):
    if not isinstance(value,(tuple,list)) or not 1<=len(value)<=16 or any(type(n) is not int or n<0 for n in value):raise ValueError("Invalid numeric server version")
    return tuple(value)

def server_version(db):
    with db.engine.connect() as connection:
        dialect=connection.dialect
        version=dialect.server_version_info
        return {"dialect":dialect.name,"driver":dialect.driver,"version":list(version) if version is not None else None}

def require_server_version(db,minimum,*,dialect=None):
    required=_version(minimum)
    if dialect is not None and (not isinstance(dialect,str) or not dialect):raise ValueError("Invalid dialect")
    info=server_version(db)
    if dialect is not None and info["dialect"]!=dialect:raise RuntimeError("Unexpected database dialect")
    if info["version"] is None:raise RuntimeError("Database server version unavailable")
    actual=_version(info["version"])
    length=max(len(actual),len(required))
    if actual+(0,)*(length-len(actual))<required+(0,)*(length-len(required)):raise RuntimeError("Database server version below minimum")
    return info

def numeric_version(value):
    if not isinstance(value,(list,tuple)) or not 1<=len(value)<=8 or any(type(v) is not int or v<0 for v in value):raise ValueError("Numeric version required")
    return tuple(value)

def compare_versions(left,right):
    a=numeric_version(left);b=numeric_version(right)
    size=max(len(a),len(b));a+= (0,)*(size-len(a));b+=(0,)*(size-len(b))
    return (a>b)-(a<b)

def version_at_least(info,minimum):
    numeric_version(minimum)
    return info["version"] is not None and compare_versions(info["version"],minimum)>=0

def version_below(info,maximum):
    numeric_version(maximum)
    return info["version"] is not None and compare_versions(info["version"],maximum)<0

def version_in_range(info,minimum,maximum):
    if compare_versions(minimum,maximum)>=0:raise ValueError("Invalid version range")
    return version_at_least(info,minimum) and version_below(info,maximum)

def require_dialect(info,dialect):
    if info["dialect"]!=dialect:raise RuntimeError("Database dialect mismatch")
    return info

def version_string(info):
    version=info["version"]
    return None if version is None else ".".join(map(str,numeric_version(version)))

def compatibility_report(info,*,dialect,minimum,maximum=None):
    version_ok=version_at_least(info,minimum) if maximum is None else version_in_range(info,minimum,maximum)
    return {"dialect":info["dialect"],"driver":info["driver"],"version":version_string(info),"dialect_matches":info["dialect"]==dialect,"version_matches":version_ok,"compatible":info["dialect"]==dialect and version_ok}

def database_compatibility(db,**policy):
    return compatibility_report(server_version(db),**policy)

def require_compatible_database(db,**policy):
    result=database_compatibility(db,**policy)
    if not result["compatible"]:raise RuntimeError("Database version incompatible")
    return result

def parse_version_text(value):
    import re
    if not isinstance(value,str) or not re.fullmatch(r'[0-9]{1,9}(?:\.[0-9]{1,9}){0,7}',value):raise ValueError('Invalid version text')
    return tuple(map(int,value.split('.')))

def normalize_version_info(info):
    if not isinstance(info,dict) or set(info)!={'dialect','driver','version'} or any(not isinstance(info[k],str) or not info[k] for k in ('dialect','driver')):raise ValueError('Invalid server information')
    return {**info,'version':None if info['version'] is None else numeric_version(info['version'])}

def version_policy(minimum,*,maximum=None,drivers=None):
    minimum=numeric_version(minimum)
    maximum=None if maximum is None else numeric_version(maximum)
    if maximum is not None and compare_versions(minimum,maximum)>=0:raise ValueError('Invalid range')
    if drivers is not None and (not isinstance(drivers,(tuple,list)) or not drivers or any(not isinstance(v,str) or not v for v in drivers) or len(set(drivers))!=len(drivers)):raise ValueError('Invalid drivers')
    return {'minimum':minimum,'maximum':maximum,'drivers':None if drivers is None else tuple(drivers)}

def version_policy_matrix(policies):
    if not isinstance(policies,dict) or not policies or len(policies)>100 or any(not isinstance(k,str) or not k or not isinstance(v,dict) for k,v in policies.items()):raise ValueError('Invalid matrix')
    return {k:version_policy(**v) for k,v in policies.items()}

def evaluate_version_policy(info,policies):
    info=normalize_version_info(info);policies=version_policy_matrix(policies);p=policies.get(info['dialect'])
    if p is None:return {'compatible':False,'reason':'dialect'}
    if p['drivers'] is not None and info['driver'] not in p['drivers']:return {'compatible':False,'reason':'driver'}
    if info['version'] is None:return {'compatible':False,'reason':'unknown-version'}
    if not version_at_least(info,p['minimum']) or p['maximum'] is not None and not version_below(info,p['maximum']):return {'compatible':False,'reason':'version'}
    return {'compatible':True,'reason':None}

def require_version_policy(info,policies):
    result=evaluate_version_policy(info,policies)
    if not result['compatible']:raise RuntimeError('Database compatibility gate failed: '+result['reason'])
    return normalize_version_info(info)

def database_policy_report(databases,policies):
    if not isinstance(databases,dict) or not 1<=len(databases)<=100 or any(not isinstance(k,str) or not k for k in databases):raise ValueError('Invalid database inventory')
    version_policy_matrix(policies)
    return {k:evaluate_version_policy(server_version(db),policies) for k,db in databases.items()}

def version_inventory_report(inventory,policies):
    if not isinstance(inventory,dict) or not 1<=len(inventory)<=100:raise ValueError('Invalid inventory')
    return {k:evaluate_version_policy(v,policies) for k,v in inventory.items()}

def version_inventory_changes(before,after):
    a={k:normalize_version_info(v) for k,v in before.items()};b={k:normalize_version_info(v) for k,v in after.items()}
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def require_database_policy_matrix(databases,policies):
    report=database_policy_report(databases,policies)
    if any(not v['compatible'] for v in report.values()):raise RuntimeError('Database deployment gate failed')
    return report
