import email
from pathlib import Path,PurePosixPath
from zipfile import ZipFile

def validate_wheel(path,*,name,version,required=()):
    errors=[]
    with ZipFile(Path(path)) as wheel:
        names=wheel.namelist()
        if len(names)!=len(set(names)):errors.append("Duplicate archive entries")
        if any(PurePosixPath(n).is_absolute() or ".." in PurePosixPath(n).parts or "\\" in n for n in names):errors.append("Unsafe archive path")
        metadata=[n for n in names if n.endswith(".dist-info/METADATA")]
        if len(metadata)!=1:errors.append("Expected one metadata file")
        else:
            message=email.message_from_bytes(wheel.read(metadata[0]))
            normalize=lambda s:s.lower().replace("_","-") if s else ""
            if normalize(message.get("Name"))!=normalize(name):errors.append("Package name mismatch")
            if message.get("Version")!=version:errors.append("Package version mismatch")
            base=metadata[0].rsplit("/",1)[0]
            for file in ("WHEEL","RECORD"):
                if base+"/"+file not in names:errors.append("Missing "+file)
        errors.extend("Missing required entry: "+entry for entry in required if entry not in names)
    return {"valid":not errors,"errors":errors}
