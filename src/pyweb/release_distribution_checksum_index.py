import hashlib
from pathlib import Path

def distribution_checksums(root,*,max_bytes=536870912,max_files=100,max_total_bytes=None):
    if type(max_bytes) is not int or max_bytes<1 or type(max_files) is not int or not 1<=max_files<=10000 or (max_total_bytes is not None and (type(max_total_bytes) is not int or max_total_bytes<1)):raise ValueError("Invalid budget")
    result={};aggregate=0
    paths=[]
    for path in Path(root).iterdir():
        if path.name.endswith((".whl",".tar.gz")):
            paths.append(path)
            if len(paths)>max_files:raise ValueError("Distribution inventory exceeded")
    for path in sorted(paths):
        if path.is_symlink() or not path.is_file():raise ValueError("Invalid distribution")
        digest=hashlib.sha256()
        total=0
        with path.open("rb") as stream:
            for chunk in iter(lambda:stream.read(65536),b""):
                total+=len(chunk);aggregate+=len(chunk)
                if total>max_bytes or (max_total_bytes is not None and aggregate>max_total_bytes):raise ValueError("Distribution too large")
                digest.update(chunk)
        if not total:raise ValueError("Empty distribution")
        result[path.name]=digest.hexdigest()
    if not result:raise ValueError("No distributions")
    return result

def validate_checksum_manifest(manifest):
    import re
    if not isinstance(manifest,dict) or not 1<=len(manifest)<=10000 or any(not isinstance(k,str) or not k.isprintable() or len(k)>255 or '/' in k or '\\' in k or not k.endswith(('.whl','.tar.gz')) or not isinstance(v,str) or not re.fullmatch(r'[a-f0-9]{64}',v) for k,v in manifest.items()): raise ValueError('Invalid distribution manifest')
    return dict(sorted(manifest.items()))

def checksum_manifest_document(manifest):
    return ''.join(f'{v}  {k}\\n' for k,v in validate_checksum_manifest(manifest).items()).replace('\\n','\n')

def checksum_manifest_parse(document):
    if not isinstance(document,str) or len(document)>4194304: raise ValueError('Invalid checksum document')
    result={}
    for line in document.splitlines():
        digest,sep,name=line.partition('  ')
        if not sep or name in result: raise ValueError('Invalid checksum row')
        result[name]=digest
    return validate_checksum_manifest(result)

def checksum_manifest_changes(before,after):
    a,b=map(validate_checksum_manifest,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def checksum_verify(root,expected,**options):
    import hmac
    wanted=validate_checksum_manifest(expected);actual=distribution_checksums(root,**options)
    if actual.keys()!=wanted.keys() or any(not hmac.compare_digest(v,wanted[k]) for k,v in actual.items()): raise ValueError('Distribution checksum mismatch')
    return actual

def checksum_manifest_digest(manifest):
    return hashlib.sha256(checksum_manifest_document(manifest).encode('utf-8')).hexdigest()

def checksum_manifest_kinds(manifest):
    rows=validate_checksum_manifest(manifest)
    return {'wheel':tuple(k for k in rows if k.endswith('.whl')),'sdist':tuple(k for k in rows if k.endswith('.tar.gz'))}

def checksum_require_kinds(manifest,*,wheel=True,sdist=True):
    if type(wheel) is not bool or type(sdist) is not bool: raise ValueError('Invalid policy')
    rows=validate_checksum_manifest(manifest);kinds=checksum_manifest_kinds(rows)
    if wheel and not kinds['wheel'] or sdist and not kinds['sdist']: raise ValueError('Missing distribution kind')
    return rows

def checksum_release_report(root,**options):
    rows=distribution_checksums(root,**options)
    return {'count':len(rows),'digest':checksum_manifest_digest(rows),'kinds':checksum_manifest_kinds(rows)}

def checksum_require_release(root,expected,**options):
    rows=checksum_verify(root,expected,**options)
    return checksum_require_kinds(rows)

def checksum_manifest_select(manifest, names):
    validate_checksum_manifest(manifest)
    return {name: manifest[name] for name in names}

def checksum_manifest_merge(*manifests):
    result = {}
    for manifest in manifests:
        validate_checksum_manifest(manifest)
        for name, digest in manifest.items():
            if name in result and result[name] != digest:
                raise ValueError("conflicting checksum")
            result[name] = digest
    return result

def checksum_manifest_names(manifest):
    validate_checksum_manifest(manifest)
    return tuple(sorted(manifest))

def checksum_manifest_require_names(manifest, names):
    if set(checksum_manifest_names(manifest)) != set(names):
        raise ValueError("unexpected distribution inventory")
    return manifest

def checksum_manifest_verify_digest(manifest, expected):
    import hmac
    return hmac.compare_digest(checksum_manifest_digest(manifest), expected)

def checksum_manifest_count(manifest):
    return len(checksum_manifest_names(manifest))

def checksum_manifest_read(path, *, maximum=1048576):
    from pathlib import Path
    if type(maximum) is not int or maximum < 1:
        raise ValueError("invalid read limit")
    with Path(path).open("rb") as stream:
        data = stream.read(maximum + 1)
    if len(data) > maximum:
        raise ValueError("manifest too large")
    return checksum_manifest_parse(data.decode("utf-8"))

def checksum_manifest_write(path, manifest):
    import os
    import tempfile
    from pathlib import Path
    validate_checksum_manifest(manifest)
    path = Path(path)
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(checksum_manifest_document(manifest))
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return path

def checksum_manifest_roundtrip(manifest):
    validate_checksum_manifest(manifest)
    return checksum_manifest_parse(checksum_manifest_document(manifest))

def checksum_manifest_verify_file(path, expected):
    return checksum_manifest_verify_digest(checksum_manifest_read(path), expected)
