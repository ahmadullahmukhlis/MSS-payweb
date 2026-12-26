from dataclasses import dataclass

@dataclass(frozen=True)
class CopyResult:
    bytes_written:int
    chunks:int

def copy_stream(source,destination,*,maximum=10485760,chunk_size=65536):
    if type(maximum) is not int or maximum<0 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:
        raise ValueError("Invalid limits")
    total=chunks=0
    while True:
        data=source.read(min(chunk_size,maximum-total+1))
        if not isinstance(data,bytes): raise TypeError("Expected binary stream")
        if not data: return CopyResult(total,chunks)
        if total+len(data)>maximum: raise ValueError("Copy exceeds limit")
        offset=0
        while offset<len(data):
            written=destination.write(data[offset:])
            if type(written) is not int or not 1<=written<=len(data)-offset:raise OSError("Incomplete write")
            offset+=written
        total+=offset
        chunks+=1

def copy_result_document(result):
    if not isinstance(result,CopyResult) or any(type(v) is not int or v<0 for v in (result.bytes_written,result.chunks)): raise ValueError("Invalid copy result")
    return {"bytes_written":result.bytes_written,"chunks":result.chunks}

def copy_result_from_document(row):
    if not isinstance(row,dict) or set(row)!={"bytes_written","chunks"}: raise ValueError("Invalid copy document")
    result=CopyResult(**row);copy_result_document(result);return result

def copy_bytes(data,destination,**options):
    from io import BytesIO
    if not isinstance(data,bytes): raise TypeError("Expected bytes")
    return copy_stream(BytesIO(data),destination,**options)

def copy_to_bytes(source,**options):
    from io import BytesIO
    destination=BytesIO();copy_stream(source,destination,**options);return destination.getvalue()

def copy_file_exclusive(source,destination,**options):
    from pathlib import Path
    path=Path(destination)
    with open(source,"rb") as reader:
        writer=path.open("xb")
        try:
            with writer: return copy_stream(reader,writer,**options)
        except BaseException:
            path.unlink(missing_ok=True);raise

def copy_progress(result,expected_size):
    row=copy_result_document(result)
    if type(expected_size) is not int or expected_size<row["bytes_written"]: raise ValueError("Invalid expected size")
    return {**row,"remaining":expected_size-row["bytes_written"],"complete":expected_size==row["bytes_written"]}

def copy_exact(source,destination,expected_size,*,chunk_size=65536):
    if type(expected_size) is not int or expected_size<0: raise ValueError("Invalid expected size")
    result=copy_stream(source,destination,maximum=expected_size,chunk_size=chunk_size)
    if result.bytes_written!=expected_size: raise ValueError("Truncated transfer")
    return result

def copy_digest(source,destination,**options):
    import hashlib
    h=hashlib.sha256()
    class Writer:
        def write(self,data):
            written=destination.write(data)
            if type(written) is int and 1<=written<=len(data): h.update(data[:written])
            return written
    result=copy_stream(source,Writer(),**options)
    return {**copy_result_document(result),"sha256":h.hexdigest()}

def copy_verify(source,destination,expected_digest,**options):
    import re,hmac
    if not isinstance(expected_digest,str) or not re.fullmatch(r"[a-f0-9]{64}",expected_digest): raise ValueError("Invalid digest")
    result=copy_digest(source,destination,**options)
    if not hmac.compare_digest(result["sha256"],expected_digest): raise ValueError("Transfer digest mismatch")
    return result

def copy_results_total(results):
    from itertools import islice
    rows=tuple(islice(results,1001))
    if len(rows)>1000: raise ValueError("Too many results")
    documents=tuple(map(copy_result_document,rows))
    return CopyResult(sum(r["bytes_written"] for r in documents),sum(r["chunks"] for r in documents))

def copy_transfer_policy(*,maximum=10485760,chunk_size=65536,expected_size=None,expected_digest=None):
    import re
    if type(maximum) is not int or not 0<=maximum<=2**40 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid copy policy")
    if expected_size is not None and (type(expected_size) is not int or not 0<=expected_size<=maximum):raise ValueError("Invalid expected size")
    if expected_digest is not None and (not isinstance(expected_digest,str) or not re.fullmatch(r"[a-f0-9]{64}",expected_digest)):raise ValueError("Invalid digest")
    return dict(maximum=maximum,chunk_size=chunk_size,expected_size=expected_size,expected_digest=expected_digest)

def copy_validate_transfer(result,policy):
    import hmac
    policy=copy_transfer_policy(**policy)
    if result["bytes_written"]>policy["maximum"] or policy["expected_size"] is not None and result["bytes_written"]!=policy["expected_size"]:raise ValueError("Size mismatch")
    if policy["expected_digest"] is not None and not hmac.compare_digest(result["sha256"],policy["expected_digest"]):raise ValueError("Digest mismatch")
    return result

def copy_stage(source,stage,policy):
    policy=copy_transfer_policy(**policy)
    return copy_validate_transfer(copy_digest(source,stage,maximum=policy["maximum"],chunk_size=policy["chunk_size"]),policy)

def copy_atomic_publish(source,target,*,policy=None,exclusive=False):
    import os
    from tempfile import NamedTemporaryFile
    from pathlib import Path
    policy=copy_transfer_policy(**(policy or {}))
    if type(exclusive) is not bool:raise ValueError("Invalid publication mode")
    target=Path(target);temporary=None
    try:
        with NamedTemporaryFile(dir=target.parent,prefix=".copy-",delete=False) as stage:
            temporary=stage.name;result=copy_stage(source,stage,policy)
            stage.flush();os.fsync(stage.fileno())
        if exclusive:os.link(temporary,target)
        else:os.replace(temporary,target);temporary=None
        return result
    finally:
        if temporary is not None:
            try:os.unlink(temporary)
            except FileNotFoundError:pass

def copy_verified_file(source,target,*,policy=None,exclusive=False):
    with open(source,"rb") as reader:return copy_atomic_publish(reader,target,policy=policy,exclusive=exclusive)

def copy_verified_bytes(data,target,*,policy=None,exclusive=False):
    from io import BytesIO
    if not isinstance(data,bytes):raise TypeError("Expected bytes")
    return copy_atomic_publish(BytesIO(data),target,policy=policy,exclusive=exclusive)

def copy_verify_only(source,policy):
    class Sink:
        def write(self,data):return len(data)
    return copy_stage(source,Sink(),policy)

def copy_verified_under(source,root,relative,*,policy=None,exclusive=False):
    from .filesystem_paths import resolve_under
    return copy_atomic_publish(source,resolve_under(root,relative),policy=policy,exclusive=exclusive)

def copy_authorized_publish(source,target,*,actor,authorize,policy=None,exclusive=False):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,target) is not True:raise PermissionError("Copy denied")
    return copy_atomic_publish(source,target,policy=policy,exclusive=exclusive)

def copy_staged_bytes(source,*,policy=None):
    from io import BytesIO
    output=BytesIO();result=copy_stage(source,output,copy_transfer_policy(**(policy or {})))
    return output.getvalue(),result

def resume_policy(offset,expected_size,expected_digest,*,chunk_size=65536):
    policy=copy_transfer_policy(maximum=expected_size,chunk_size=chunk_size,expected_size=expected_size,expected_digest=expected_digest)
    if type(offset) is not int or not 0<=offset<=expected_size or expected_digest is None:raise ValueError("Invalid resume offset")
    return {"offset":offset,"policy":policy}

def resume_prefix_digest(prefix,offset,*,chunk_size=65536):
    import hashlib
    if type(offset) is not int or offset<0 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid prefix")
    h=hashlib.sha256();remaining=offset
    while remaining:
        chunk=prefix.read(min(remaining,chunk_size))
        if not isinstance(chunk,bytes) or not chunk or len(chunk)>remaining:raise ValueError("Invalid prefix")
        h.update(chunk);remaining-=len(chunk)
    if prefix.read(1)!=b"":raise ValueError("Prefix size mismatch")
    return h.hexdigest()

def resume_verify_prefix(prefix,offset,expected,**options):
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected) or not hmac.compare_digest(resume_prefix_digest(prefix,offset,**options),expected):raise ValueError("Prefix digest mismatch")
    prefix.seek(0)
    return prefix

def resume_source(prefix,suffix,offset):
    if type(offset) is not int or offset<0:raise ValueError("Invalid offset")
    class Reader:
        remaining=offset
        def read(self,size):
            if self.remaining:
                chunk=prefix.read(min(size,self.remaining))
                if not isinstance(chunk,bytes) or not chunk or len(chunk)>min(size,self.remaining):raise ValueError("Prefix truncated")
                self.remaining-=len(chunk)
                return chunk
            return suffix.read(size)
    return Reader()

def resume_publish(prefix,suffix,target,contract,*,prefix_digest,exclusive=False):
    contract=resume_policy(contract["offset"],contract["policy"]["expected_size"],contract["policy"]["expected_digest"],chunk_size=contract["policy"]["chunk_size"])
    prefix=resume_verify_prefix(prefix,contract["offset"],prefix_digest,chunk_size=contract["policy"]["chunk_size"])
    return copy_atomic_publish(resume_source(prefix,suffix,contract["offset"]),target,policy=contract["policy"],exclusive=exclusive)

def resume_remaining(contract):
    return contract["policy"]["expected_size"]-contract["offset"]

def resume_request_headers(contract):
    return {"Range":f'bytes={contract["offset"]}-'} if resume_remaining(contract) else {}

def resume_content_range(contract,value):
    expected=f'bytes {contract["offset"]}-{contract["policy"]["expected_size"]-1}/{contract["policy"]["expected_size"]}'
    if not resume_remaining(contract) or value!=expected:raise ValueError("Unexpected content range")
    return value

def resume_report(contract):
    return {"offset":contract["offset"],"remaining":resume_remaining(contract),"total":contract["policy"]["expected_size"]}

def resume_authorized_publish(prefix,suffix,target,contract,*,prefix_digest,actor,authorize,exclusive=False):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,target) is not True:raise PermissionError("Resume denied")
    return resume_publish(prefix,suffix,target,contract,prefix_digest=prefix_digest,exclusive=exclusive)


async def copy_async_stream(source,destination,*,maximum=10485760,chunk_size=65536,max_chunks=100000):
    """Copy awaitable binary streams, supporting short writes and bounded reads.

    The caller owns stream lifetimes and must discard partial output on failure.
    """
    import hashlib
    if type(maximum) is not int or maximum<0 or type(chunk_size) is not int or not 1<=chunk_size<=1048576 or type(max_chunks) is not int or not 1<=max_chunks<=1000000:
        raise ValueError("Invalid limits")
    digest=hashlib.sha256()
    total=chunks=0
    while True:
        requested=min(chunk_size,maximum-total+1)
        data=await source.read(requested)
        if not isinstance(data,bytes):raise TypeError("Expected binary stream")
        if not data:return {"bytes_written":total,"chunks":chunks,"sha256":digest.hexdigest()}
        if len(data)>requested or total+len(data)>maximum or chunks>=max_chunks:
            raise ValueError("Copy exceeds limit")
        offset=0
        while offset<len(data):
            written=await destination.write(data[offset:])
            if type(written) is not int or not 1<=written<=len(data)-offset:
                raise OSError("Incomplete write")
            digest.update(data[offset:offset+written])
            offset+=written
        total+=offset
        chunks+=1
