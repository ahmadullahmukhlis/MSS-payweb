import base64,csv,hashlib,io,zipfile
from pathlib import PurePosixPath

def verify_record(path,*,max_bytes=536870912,max_members=20000,max_record_bytes=8388608):
    if any(type(v) is not int or v<1 for v in (max_bytes,max_members,max_record_bytes)):
        raise ValueError("Invalid wheel budget")
    with zipfile.ZipFile(path) as archive:
        entries=archive.infolist()
        names={e.filename for e in entries}
        if len(entries)>max_members or len(names)!=len(entries) or sum(e.file_size for e in entries)>max_bytes:raise ValueError("Invalid wheel budget")
        files={e.filename:e for e in entries if not e.is_dir()}
        for name in names:
            p=PurePosixPath(name)
            if p.is_absolute() or not p.parts or ".." in p.parts or "\\" in name or p.as_posix()!=name.rstrip("/") or not name.isprintable():
                raise ValueError("Invalid archive path")
        records=[name for name in files if name.endswith(".dist-info/RECORD")]
        if len(records)!=1:raise ValueError("Missing unique RECORD")
        record=records[0]
        if files[record].file_size>max_record_bytes:raise ValueError("RECORD budget exceeded")
        with archive.open(record) as stream:raw=stream.read(max_record_bytes+1)
        if len(raw)>max_record_bytes:raise ValueError("RECORD budget exceeded")
        seen=set()
        for row in csv.reader(io.StringIO(raw.decode("utf-8"))):
            if len(row)!=3:raise ValueError("Invalid RECORD row")
            name,digest,size=row
            if name in seen or name not in files:raise ValueError("Invalid RECORD entry")
            seen.add(name)
            if name==record:
                if digest or size:raise ValueError("Invalid RECORD self entry")
                continue
            sha=hashlib.sha256()
            count=0
            with archive.open(name) as stream:
                while chunk:=stream.read(65536):
                    count+=len(chunk)
                    if count>files[name].file_size:raise ValueError("Invalid wheel member size")
                    sha.update(chunk)
            expected="sha256="+base64.urlsafe_b64encode(sha.digest()).decode().rstrip("=")
            if digest!=expected or size!=str(count):raise ValueError("RECORD integrity mismatch")
        if seen!=set(files):raise ValueError("Unrecorded wheel files")
        return len(seen)
