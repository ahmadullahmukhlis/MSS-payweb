import hashlib
import json
def scoped_key(namespace: str, *parts: str, version: int=1) -> str:
    if not isinstance(namespace,str) or not namespace or type(version) is not int or version<1 or any(not isinstance(p,str) for p in parts): raise ValueError("Invalid key components")
    if len(namespace)>512 or len(parts)>32 or any(len(part)>1024 for part in parts) or version>=2**63:
        raise ValueError("Cache key exceeds budget")
    payload=json.dumps([namespace,version,*parts],ensure_ascii=True,separators=(',',':'))
    return 'pyweb:'+hashlib.sha256(payload.encode()).hexdigest()

def scoped_key_batch(namespace,entries,*,version=1):
    if not isinstance(entries,(list,tuple)) or len(entries)>500 or any(not isinstance(e,(tuple,list)) for e in entries): raise ValueError('Invalid key inventory')
    return tuple(scoped_key(namespace,*e,version=version) for e in entries)

def scoped_key_mapping(namespace,entries,*,version=1):
    if not isinstance(entries,dict) or len(entries)>500 or any(not isinstance(k,str) or not isinstance(v,(tuple,list)) for k,v in entries.items()): raise ValueError('Invalid key mapping')
    return {k:scoped_key(namespace,*v,version=version) for k,v in entries.items()}

def is_scoped_key(value):
    import re
    return isinstance(value,str) and re.fullmatch(r'pyweb:[0-9a-f]{64}',value) is not None

def require_scoped_key(value):
    if not is_scoped_key(value): raise ValueError('Invalid scoped key')
    return value

def scoped_key_matches(key,namespace,*parts,version=1):
    from hmac import compare_digest
    return is_scoped_key(key) and compare_digest(key,scoped_key(namespace,*parts,version=version))

def scoped_key_versions(namespace,parts,versions):
    if not isinstance(parts,(tuple,list)) or not isinstance(versions,(tuple,list)) or len(versions)>100 or len(set(versions))!=len(versions): raise ValueError('Invalid version inventory')
    return {v:scoped_key(namespace,*parts,version=v) for v in versions}

def scoped_key_factory(namespace,*,version=1):
    scoped_key(namespace,version=version)
    return lambda *parts:scoped_key(namespace,*parts,version=version)

def scoped_key_digest(key):
    return require_scoped_key(key).split(':',1)[1]

def scoped_key_unique_batch(namespace,entries,*,version=1):
    keys=scoped_key_batch(namespace,entries,version=version)
    if len(set(keys))!=len(keys): raise ValueError('Duplicate scoped key')
    return keys

def scoped_key_partition(keys,partitions):
    if type(partitions) is not int or not 1<=partitions<=4096 or not isinstance(keys,(tuple,list)) or len(keys)>500: raise ValueError('Invalid partition policy')
    return {k:int(scoped_key_digest(k),16)%partitions for k in keys}


def scoped_key_candidates(namespace, parts, *, current, previous=()):
    """Return current key first, followed by explicitly admitted legacy versions."""
    if not isinstance(previous, (tuple, list)) or len(previous) > 99:
        raise ValueError("Invalid previous versions")
    versions = (current, *previous)
    if len(set(versions)) != len(versions):
        raise ValueError("Duplicate key versions")
    return tuple(scoped_key_versions(namespace, parts, versions).values())


def scoped_key_version_match(key, namespace, parts, versions):
    from hmac import compare_digest
    require_scoped_key(key)
    return next((version for version, candidate in scoped_key_versions(namespace, parts, versions).items() if compare_digest(key, candidate)), None)


def scoped_key_rotation(namespace, entries, *, old_version, new_version):
    if old_version == new_version:
        raise ValueError("Rotation requires distinct versions")
    old_keys = scoped_key_unique_batch(namespace, entries, version=old_version)
    new_keys = scoped_key_unique_batch(namespace, entries, version=new_version)
    return dict(zip(old_keys, new_keys, strict=True))


def scoped_key_group_by_partition(keys, partitions):
    mapping = scoped_key_partition(keys, partitions)
    result = {}
    for key, partition in mapping.items():
        result.setdefault(partition, []).append(key)
    return {partition: tuple(values) for partition, values in result.items()}


def scoped_key_partition_counts(keys, partitions):
    return {partition: len(values) for partition, values in scoped_key_group_by_partition(keys, partitions).items()}


def scoped_key_bucket(key, buckets):
    return scoped_key_partition([key], buckets)[key]


def scoped_key_rendezvous(key, nodes):
    """Select a stable node using rendezvous hashing; ties break by node name."""
    digest = scoped_key_digest(key)
    if not isinstance(nodes, (list, tuple)) or not 1 <= len(nodes) <= 500 or any(not isinstance(node, str) or not node or len(node) > 512 for node in nodes) or len(set(nodes)) != len(nodes):
        raise ValueError("Invalid node inventory")
    return max(nodes, key=lambda node: (hashlib.sha256(json.dumps([digest, node], separators=(",", ":")).encode()).digest(), node))


def scoped_key_route_many(keys, nodes):
    if not isinstance(keys, (list, tuple)) or len(keys) > 500:
        raise ValueError("Invalid key inventory")
    return {key: scoped_key_rendezvous(key, nodes) for key in keys}


def scoped_key_route_changes(keys, before, after):
    old, new = scoped_key_route_many(keys, before), scoped_key_route_many(keys, after)
    return {key: (old[key], new[key]) for key in old if old[key] != new[key]}


def scoped_key_inventory_difference(before, after):
    if not isinstance(before, (tuple, list)) or not isinstance(after, (tuple, list)) or len(before) > 500 or len(after) > 500:
        raise ValueError("Invalid key inventory")
    old = tuple(dict.fromkeys(require_scoped_key(key) for key in before))
    new = tuple(dict.fromkeys(require_scoped_key(key) for key in after))
    return {"added": tuple(key for key in new if key not in old),
            "removed": tuple(key for key in old if key not in new),
            "unchanged": tuple(key for key in old if key in new)}
