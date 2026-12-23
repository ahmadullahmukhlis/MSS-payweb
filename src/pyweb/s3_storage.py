"""Private S3-compatible storage with optional prefix isolation."""
from tempfile import SpooledTemporaryFile


def _key(name):
    if not isinstance(name, str) or not name or any(ord(c) < 32 or ord(c) == 127 for c in name) or '\\' in name:
        raise ValueError('Invalid object name')
    if any(part in ('', '.', '..') for part in name.split('/')):
        raise ValueError('Invalid object name')
    if len(name.encode('utf-8')) > 1024:
        raise ValueError('Object name too long')
    return name


class S3Storage:
    def __init__(self, bucket, *, prefix='', client=None, **options):
        if not bucket:
            raise ValueError('Bucket is required')
        if client is None:
            import boto3
            client = boto3.client('s3', **options)
        elif options:
            raise ValueError('Client options cannot accompany an injected client')
        self.client, self.bucket = client, bucket
        self.prefix = _key(prefix.rstrip('/')) + '/' if prefix else ''

    def key(self, name):
        return _key(self.prefix + _key(name))

    def put(self, name, data, *, content_type=None):
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError('Expected bytes')
        params={'Bucket':self.bucket,'Key':self.key(name),'Body':bytes(data)}
        if content_type is not None:
            import re
            if not isinstance(content_type,str) or len(content_type)>255 or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",content_type):
                raise ValueError("Invalid content type")
            params['ContentType']=content_type
        self.client.put_object(**params)

    def put_stream(self, name, chunks, *, max_bytes, content_type=None):
        if content_type is not None:
            import re
            if not isinstance(content_type,str) or len(content_type)>255 or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",content_type):
                raise ValueError('Invalid content type')
        if type(max_bytes) is not int or max_bytes < 0:
            raise ValueError('Invalid byte limit')
        key = self.key(name)
        total = 0
        with SpooledTemporaryFile(max_size=1024*1024, mode='w+b') as stream:
            for chunk in chunks:
                if not isinstance(chunk, (bytes, bytearray, memoryview)):
                    raise TypeError('Expected byte chunks')
                chunk = bytes(chunk)
                total += len(chunk)
                if total > max_bytes:
                    raise ValueError('Storage byte limit exceeded')
                stream.write(chunk)
            stream.seek(0)
            options={} if content_type is None else {'ExtraArgs':{'ContentType':content_type}}
            self.client.upload_fileobj(stream, self.bucket, key, **options)
        return total

    def open_read(self, name):
        return self.client.get_object(Bucket=self.bucket, Key=self.key(name))['Body']

    def get(self, name):
        body = self.open_read(name)
        try:
            return body.read()
        finally:
            body.close()

    def get_bounded(self,name,*,max_bytes):
        if type(max_bytes) is not int or not 0<=max_bytes<=2**31-2:raise ValueError("Invalid byte budget")
        body=self.open_read(name)
        chunks=[];total=0
        try:
            while True:
                chunk=body.read(min(65536,max_bytes-total+1))
                if not chunk:break
                total+=len(chunk)
                if total>max_bytes:raise ValueError("Storage byte limit exceeded")
                chunks.append(chunk)
            return b"".join(chunks)
        finally:
            body.close()

    def put_verified(self,name,chunks,expected,*,max_bytes,content_type=None):
        """Verify a streamed digest before the existing upload pipeline publishes."""
        import hashlib,hmac,re
        if not isinstance(expected,str) or not re.fullmatch(r"[A-Fa-f0-9]{64}",expected):
            raise ValueError("Invalid SHA-256 checksum")
        digest=hashlib.sha256()
        def verified():
            for chunk in chunks:
                if not isinstance(chunk,(bytes,bytearray,memoryview)):raise TypeError("Expected bytes")
                chunk=bytes(chunk)
                digest.update(chunk)
                yield chunk
            if not hmac.compare_digest(digest.hexdigest(),expected.lower()):
                raise ValueError("Storage checksum mismatch")
        return self.put_stream(name,verified(),max_bytes=max_bytes,content_type=content_type)

    def put_json(self,name,value,*,max_bytes=1024*1024):
        """Serialize UTF-8 JSON through the bounded S3 upload pipeline."""
        import json
        encoder=json.JSONEncoder(ensure_ascii=False,allow_nan=False,separators=(",",":"))
        chunks=(part.encode("utf-8") for part in encoder.iterencode(value))
        return self.put_stream(name,chunks,max_bytes=max_bytes,content_type="application/json")

    def put_text(self,name,text,*,max_bytes=1024*1024,content_type="text/plain"):
        """Upload UTF-8 text through the bounded streaming upload path."""
        if not isinstance(text,str):raise TypeError("Expected text")
        if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte limit")
        if len(text)>max_bytes:raise ValueError("Storage byte limit exceeded")
        return self.put_stream(name,(text.encode("utf-8"),),max_bytes=max_bytes,content_type=content_type)

    def read_range(self,name,offset,length):
        """Read at most length bytes using an inclusive S3 Range header."""
        if type(offset) is not int or type(length) is not int or not 0<=offset<2**63 or not 0<=length<=16*1024*1024 or offset+length>2**63:
            raise ValueError("Invalid byte range")
        key=self.key(name)
        if length==0:return b""
        response=self.client.get_object(Bucket=self.bucket,Key=key,Range=f"bytes={offset}-{offset+length-1}")
        body=response["Body"]
        try:
            import re
            match=re.fullmatch(r"bytes (\d+)-(\d+)/(\d+|\*)",response.get("ContentRange",""))
            if match is None or int(match[1])!=offset or not offset<=int(match[2])<offset+length:
                raise ValueError("Unexpected object content range")
            expected=int(match[2])-offset+1
            data=body.read(expected+1)
            if len(data)!=expected:raise ValueError("Unexpected object range length")
            return data
        finally:
            body.close()

    def get_text(self,name,*,max_bytes=1024*1024):
        """Read bounded S3 object bytes and decode strict UTF-8."""
        return self.get_bounded(name,max_bytes=max_bytes).decode("utf-8",errors="strict")

    def get_json(self,name,*,max_bytes=1024*1024):
        """Decode bounded JSON objects or arrays without accepting ambiguous values."""
        import json,math
        def pairs(items):
            result={}
            for key,value in items:
                if key in result:raise ValueError("Duplicate JSON field")
                result[key]=value
            return result
        def constant(value):raise ValueError("Nonfinite JSON value")
        def number(value):
            result=float(value)
            if not math.isfinite(result):raise ValueError("Nonfinite JSON value")
            return result
        value=json.loads(self.get_text(name,max_bytes=max_bytes),object_pairs_hook=pairs,parse_constant=constant,parse_float=number)
        json.dumps(value,ensure_ascii=False,allow_nan=False).encode("utf-8")
        return value

    def iter_chunks(self,name,*,chunk_size=65536):
        """Yield bounded chunks and close the remote response when finished."""
        if type(chunk_size) is not int or not 1<=chunk_size<=1024*1024:
            raise ValueError("Invalid storage chunk size")
        body=self.open_read(name)
        try:
            while True:
                chunk=body.read(chunk_size)
                if not chunk:return
                yield chunk
        finally:
            body.close()

    def checksum(self,name):
        """Hash object content without storing the complete object in memory."""
        import hashlib
        digest=hashlib.sha256()
        body=self.open_read(name)
        try:
            for chunk in iter(lambda:body.read(65536),b""):
                digest.update(chunk)
            return digest.hexdigest()
        finally:
            body.close()

    def matches_checksum(self,name,expected):
        """Verify the SHA-256 of downloaded object data."""
        import hmac,re
        if not isinstance(expected,str) or not re.fullmatch(r"[A-Fa-f0-9]{64}",expected):
            raise ValueError("Invalid SHA-256 checksum")
        return hmac.compare_digest(self.checksum(name),expected.lower())

    def metadata(self, name):
        info = self.client.head_object(Bucket=self.bucket, Key=self.key(name))
        return {'size': info['ContentLength'], 'modified_at': info.get('LastModified'),
                'content_type': info.get('ContentType'), 'etag': info.get('ETag')}

    def content_type(self,name):
        """Return the stored media type using an object metadata request."""
        response=self.client.head_object(Bucket=self.bucket,Key=self.key(name))
        value=response.get("ContentType")
        return value if isinstance(value,str) and value else None

    def size(self,name):
        """Return the object byte length without downloading it."""
        return self.metadata(name)["size"]

    def exists(self, name):
        from botocore.exceptions import ClientError
        try:
            self.metadata(name)
            return True
        except ClientError as exc:
            if exc.response.get('Error', {}).get('Code') in ('404', 'NoSuchKey', 'NotFound'):
                return False
            raise

    def _selected_names(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100 or any(not isinstance(name,str) for name in names):raise ValueError("Invalid object selection")
        keys=[self.key(name) for name in names]
        if len(set(keys))!=len(keys):raise ValueError("Duplicate object selection")
        return tuple(names)

    def exists_many(self,names):
        return {name:self.exists(name) for name in self._selected_names(names)}

    def metadata_many(self,names):
        return {name:self.metadata(name) for name in self._selected_names(names)}

    def checksum_many(self,names):
        return {name:self.checksum(name) for name in self._selected_names(names)}

    def get_many(self,names,*,max_bytes):
        if type(max_bytes) is not int or not 0<=max_bytes<=64*1024*1024:raise ValueError("Invalid total byte budget")
        result={}
        for name in self._selected_names(names):
            value=self.get_bounded(name,max_bytes=max_bytes)
            result[name]=value
            max_bytes-=len(value)
        return result

    def temporary_urls(self,names,*,expires=300):
        names=self._selected_names(names)
        if type(expires) is not int or not 1<=expires<=3600:raise ValueError("Invalid expiry")
        return {name:self.temporary_url(name,expires=expires) for name in names}

    def total_size(self,names):
        return sum(self.size(name) for name in self._selected_names(names))

    def missing_files(self,names):
        return [name for name,exists in self.exists_many(names).items() if not exists]

    def existing_files(self,names):
        return [name for name,exists in self.exists_many(names).items() if exists]

    def get_text_many(self,names,*,max_bytes):
        return {name:value.decode("utf-8") for name,value in self.get_many(names,max_bytes=max_bytes).items()}

    def temporary_upload_urls(self,names,*,expires=300,content_type=None):
        names=self._selected_names(names)
        if type(expires) is not int or not 1<=expires<=3600:raise ValueError("Invalid expiry")
        return {name:self.temporary_upload_url(name,expires=expires,content_type=content_type) for name in names}

    def copy(self, source, destination):
        self.client.copy_object(Bucket=self.bucket, Key=self.key(destination),
                                CopySource={'Bucket': self.bucket, 'Key': self.key(source)})

    def delete(self, name):
        self.client.delete_object(Bucket=self.bucket, Key=self.key(name))

    def delete_many(self,names):
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=1000:
            raise ValueError("Invalid object selection")
        keys=[self.key(name) for name in names]
        if len(set(keys))!=len(keys):raise ValueError("Duplicate object selection")
        result=self.client.delete_objects(Bucket=self.bucket,Delete={"Objects":[{"Key":key} for key in keys],"Quiet":False})
        requested=dict(zip(keys,names))
        errors=[]
        for item in result.get("Errors",[]):
            if item.get("Key") not in requested:raise ValueError("Unexpected deletion result")
            errors.append({"name":requested[item["Key"]],"code":str(item.get("Code","Unknown"))})
        deleted=[]
        for item in result.get("Deleted",[]):
            if item.get("Key") not in requested:raise ValueError("Unexpected deletion result")
            deleted.append(requested[item["Key"]])
        return {"deleted":deleted,"errors":errors}

    def list_page(self, directory=None, *, limit=100, cursor=None,recursive=True):
        if type(recursive) is not bool:raise ValueError('Invalid recursion policy')
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError('Invalid page size')
        prefix = self.prefix if directory is None else self.key(directory) + '/'
        params = {'Bucket': self.bucket, 'Prefix': prefix, 'MaxKeys': limit}
        if not recursive:params['Delimiter']='/'
        if cursor is not None:
            if not isinstance(cursor, str) or not cursor or len(cursor) > 8192:
                raise ValueError('Invalid cursor')
            params['ContinuationToken'] = cursor
        result = self.client.list_objects_v2(**params)
        names = []
        for item in result.get('Contents', []):
            key = item['Key']
            if not key.startswith(prefix) or key.endswith('/'):
                continue
            if not recursive and '/' in key[len(prefix):]:continue
            name = key[len(self.prefix):]
            try:
                _key(name)
            except ValueError:
                continue
            names.append(name)
        return {'files': names, 'next_cursor': result.get('NextContinuationToken') if result.get('IsTruncated') else None}

    def directories_page(self,directory=None,*,limit=100,cursor=None):
        if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid page size")
        prefix=self.prefix if directory is None else self.key(directory)+"/"
        params={"Bucket":self.bucket,"Prefix":prefix,"Delimiter":"/","MaxKeys":limit}
        if cursor is not None:
            if not isinstance(cursor,str) or not cursor or len(cursor)>8192:raise ValueError("Invalid cursor")
            params["ContinuationToken"]=cursor
        result=self.client.list_objects_v2(**params)
        names=[]
        for item in result.get("CommonPrefixes",[]):
            key=item["Prefix"]
            if not isinstance(key,str) or not key.startswith(prefix) or not key.endswith("/"):continue
            name=key[len(self.prefix):-1]
            try:_key(name)
            except ValueError:continue
            if "/" in key[len(prefix):-1] or key==prefix:continue
            names.append(name)
        return {"directories":names,"next_cursor":result.get("NextContinuationToken") if result.get("IsTruncated") else None}

    def temporary_upload_url(self,name,*,expires=300,content_type=None):
        """Presign a PUT for one validated object key."""
        if type(expires) is not int or not 1<=expires<=3600:
            raise ValueError("Expiry must be between 1 and 3600 seconds")
        params={"Bucket":self.bucket,"Key":self.key(name)}
        if content_type is not None:
            import re
            if not isinstance(content_type,str) or len(content_type)>255 or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",content_type):
                raise ValueError("Invalid content type")
            params["ContentType"]=content_type
        return self.client.generate_presigned_url("put_object",Params=params,ExpiresIn=expires,HttpMethod="PUT")

    def temporary_url(self, name, *, expires=300):
        if type(expires) is not int or not 1 <= expires <= 3600:
            raise ValueError('Expiry must be between 1 and 3600 seconds')
        return self.client.generate_presigned_url('get_object',
            Params={'Bucket': self.bucket, 'Key': self.key(name)}, ExpiresIn=expires, HttpMethod='GET')

    def put_lines(self,name,lines,*,max_bytes=1048576):
        def chunks():
            for line in lines:
                if not isinstance(line,str) or '\n' in line or '\r' in line: raise ValueError('Expected one line')
                yield (line+'\n').encode('utf-8')
        return self.put_stream(name,chunks(),max_bytes=max_bytes,content_type='text/plain')

    def get_lines(self,name,*,max_bytes=1048576):
        return self.get_text(name,max_bytes=max_bytes).splitlines()

    def iter_lines(self,name,*,max_line_bytes=65536):
        if type(max_line_bytes) is not int or not 1<=max_line_bytes<=16*1048576: raise ValueError('Invalid line budget')
        from contextlib import closing
        with closing(self.open_read(name)) as body:
            pending=bytearray()
            while True:
                chunk=body.read(65536)
                if not chunk: break
                parts=chunk.split(b'\n')
                for i,part in enumerate(parts):
                    if len(pending)+len(part)>max_line_bytes: raise ValueError('Storage line exceeds budget')
                    pending.extend(part)
                    if i<len(parts)-1:
                        yield bytes(pending).decode('utf-8').removesuffix('\r')
                        pending.clear()
            if pending: yield bytes(pending).decode('utf-8').removesuffix('\r')

    def put_json_lines(self,name,records,*,max_bytes=1048576):
        from .json_serialization import dumps
        return self.put_stream(name,((dumps(r)+'\n').encode('utf-8') for r in records),max_bytes=max_bytes,content_type='application/x-ndjson')

    def get_json_lines(self,name,*,max_records=1000,max_bytes=1048576):
        from .json_serialization import strict_lines
        return strict_lines(self.get_text(name,max_bytes=max_bytes),max_records=max_records,max_bytes=max_bytes)

    def iter_json_lines(self,name,*,max_line_bytes=65536,max_records=1000):
        from .json_serialization import strict_loads
        if type(max_records) is not int or not 1<=max_records<=100000: raise ValueError('Invalid record budget')
        count=0
        for line in self.iter_lines(name,max_line_bytes=max_line_bytes):
            if not line.strip(): continue
            count+=1
            if count>max_records: raise ValueError('Too many records')
            yield strict_loads(line,max_bytes=max_line_bytes)

    def count_lines(self,name,*,max_line_bytes=65536,max_lines=100000):
        if type(max_lines) is not int or not 1<=max_lines<=1000000: raise ValueError('Invalid line count')
        count=0
        for _ in self.iter_lines(name,max_line_bytes=max_line_bytes):
            count+=1
            if count>max_lines: raise ValueError('Too many lines')
        return count

    def read_line(self,name,index,*,max_line_bytes=65536):
        from itertools import islice
        from contextlib import closing
        if type(index) is not int or not 0<=index<100000: raise ValueError('Invalid line index')
        with closing(self.iter_lines(name,max_line_bytes=max_line_bytes)) as lines:
            return next(islice(lines,index,index+1),None)

    def is_empty_file(self,name):
        return self.size(name)==0

    def same_content(self,left,right):
        return self.size(left)==self.size(right) and self.checksum(left)==self.checksum(right)

    def etag(self,name):
        return self.metadata(name)["etag"]

    def matches_size(self,name,expected):
        if type(expected) is not int or expected<0:
            raise ValueError("Invalid expected size")
        return self.size(name)==expected

    def matches_content_type(self,name,expected):
        if not isinstance(expected,str) or not expected:
            raise ValueError("Invalid media type")
        return self.content_type(name)==expected

    def list_bounded(self,directory=None,*,maximum=1000,max_pages=100,recursive=True):
        if type(maximum) is not int or not 1<=maximum<=10000 or type(max_pages) is not int or not 1<=max_pages<=100 or type(recursive) is not bool:
            raise ValueError("Invalid listing budget")
        files=[]
        seen=set()
        cursor=None
        for _ in range(max_pages):
            page=self.list_page(directory,limit=min(1000,maximum-len(files)+1),cursor=cursor,recursive=recursive)
            files.extend(page["files"])
            if len(files)>maximum:
                raise ValueError("Object listing exceeds budget")
            cursor=page["next_cursor"]
            if cursor is None:
                return tuple(files)
            if cursor in seen:
                raise ValueError("Repeated S3 cursor")
            seen.add(cursor)
        raise ValueError("S3 page budget exceeded")

    def directory_size(self,directory,*,maximum=1000,max_pages=100):
        return sum(self.size(n) for n in self.list_bounded(directory,maximum=maximum,max_pages=max_pages))

    def object_manifest(self,names):
        return {n:{k:v for k,v in self.metadata(n).items() if k in ("size","content_type","etag")} for n in self._selected_names(names)}

    def open_if_match(self,name,etag):
        if not isinstance(etag,str) or not 1<=len(etag)<=256 or any(ord(c)<32 or ord(c)>126 for c in etag) or etag=="*":
            raise ValueError("Invalid ETag")
        return self.client.get_object(Bucket=self.bucket,Key=self.key(name),IfMatch=etag)["Body"]

    def get_if_match(self,name,etag,*,max_bytes=1048576):
        if type(max_bytes) is not int or not 0<=max_bytes<=64*1024*1024:
            raise ValueError("Invalid byte budget")
        body=self.open_if_match(name,etag)
        try:
            chunks=[]
            total=0
            while True:
                chunk=body.read(min(65536,max_bytes-total+1))
                if not chunk:
                    return b"".join(chunks)
                total+=len(chunk)
                if total>max_bytes:
                    raise ValueError("Object exceeds byte budget")
                chunks.append(chunk)
        finally:
            body.close()

    def copy_if_match(self,source,destination,etag):
        if not isinstance(etag,str) or not 1<=len(etag)<=256 or any(ord(c)<32 or ord(c)>126 for c in etag) or etag=="*":
            raise ValueError("Invalid ETag")
        src,dst=self.key(source),self.key(destination)
        if src==dst:
            raise ValueError("Source equals destination")
        return self.client.copy_object(Bucket=self.bucket,Key=dst,CopySource={"Bucket":self.bucket,"Key":src},CopySourceIfMatch=etag)

    def temporary_head_url(self,name,*,expires=300):
        if type(expires) is not int or not 1<=expires<=3600:
            raise ValueError("Invalid expiry")
        return self.client.generate_presigned_url("head_object",Params={"Bucket":self.bucket,"Key":self.key(name)},ExpiresIn=expires,HttpMethod="HEAD")
