import base64,csv,hashlib,io,zipfile
from pathlib import PurePosixPath
def verify_record(path,*,max_bytes=536870912,max_members=20000):
    with zipfile.ZipFile(path) as archive:
        entries=archive.infolist()
        names={e.filename for e in entries}
        if len(entries)>max_members or len(names)!=len(entries) or sum(e.file_size for e in entries)>max_bytes:raise ValueError("Invalid wheel budget")
        for name in names:
            p=PurePosixPath(name)
            if p.is_absolute() or ".." in p.parts or "\\" in name:raise ValueError("Invalid archive path")
        records=[name for name in names if name.endswith(".dist-info/RECORD")]
        if len(records)!=1:raise ValueError("Missing unique RECORD")
        record=records[0]
        seen=set()
        for name,digest,size in csv.reader(io.StringIO(archive.read(record).decode("utf-8"))):
            if name in seen or name not in names:raise ValueError("Invalid RECORD entry")
            seen.add(name)
            if name==record:
                if digest or size:raise ValueError("Invalid RECORD self entry")
                continue
            data=archive.read(name)
            expected="sha256="+base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
            if digest!=expected or size!=str(len(data)):raise ValueError("RECORD integrity mismatch")
        if seen!={e.filename for e in entries if not e.is_dir()}:raise ValueError("Unrecorded wheel files")
        return len(seen)
