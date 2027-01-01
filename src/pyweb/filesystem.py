"""Local filesystem disk. Its root must be controlled by the application."""
import os
from pathlib import Path
import tempfile


class Storage:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, name):
        raw = os.fspath(name)
        if not isinstance(raw, str) or '\\' in raw or '\x00' in raw:
            raise ValueError('Invalid storage path')
        relative = Path(raw)
        if relative.is_absolute() or not relative.parts or '..' in relative.parts or any(part.startswith(".pyweb-upload-") for part in relative.parts):
            raise ValueError('Invalid storage path')
        current = self.root
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError('Symbolic links are not supported')
        return current

    def put(self, name, data, *, overwrite=True):
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError('Expected bytes')
        self.put_stream(name, (data,), overwrite=overwrite)

    def create_empty(self,name,*,overwrite=False):
        """Create an empty file using atomic storage publication."""
        return self.put(name,b"",overwrite=overwrite)

    def put_stream(self, name, chunks, *, max_bytes=None, overwrite=True, max_chunks=None):
        if type(overwrite) is not bool:
            raise ValueError('Expected boolean overwrite policy')
        if max_bytes is not None and (type(max_bytes) is not int or max_bytes < 0):
            raise ValueError('Invalid byte limit')
        if max_chunks is not None and (type(max_chunks) is not int or max_chunks<1):
            raise ValueError('Invalid chunk count budget')
        destination = self.path(name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix='.pyweb-upload-', dir=destination.parent)
        total = 0
        try:
            with os.fdopen(fd, 'wb') as stream:
                for count,chunk in enumerate(chunks,1):
                    if max_chunks is not None and count>max_chunks:raise ValueError('Storage chunk count exceeded')
                    if not isinstance(chunk, (bytes, bytearray, memoryview)):
                        raise TypeError('Expected byte chunks')
                    size=chunk.nbytes if isinstance(chunk,memoryview) else len(chunk)
                    if max_bytes is not None and total+size>max_bytes:
                        raise ValueError('Storage byte limit exceeded')
                    chunk=bytes(chunk)
                    total+=len(chunk)
                    if max_bytes is not None and total>max_bytes:raise ValueError('Storage byte limit exceeded')
                    stream.write(chunk)
                stream.flush()
                os.fsync(stream.fileno())
            if overwrite:
                os.replace(temporary, destination)
            else:
                # Publish a fully written file only if the destination is absent.
                # Linking within the same directory is atomic; no exists/rename race.
                os.link(temporary, destination)
        finally:
            Path(temporary).unlink(missing_ok=True)
        return total

    def append_stream(self, name, chunks, *, max_bytes=10485760,max_chunks=None):
        """Atomically replace a file with its old bytes followed by new chunks.

        Concurrent writers require external coordination.
        """
        if type(max_bytes) is not int or not 0 <= max_bytes <= 2**31-2:
            raise ValueError("Invalid append budget")
        if max_chunks is not None and (type(max_chunks) is not int or max_chunks<1):raise ValueError("Invalid chunk count budget")
        def combined():
            if self.exists(name):
                yield from self.iter_chunks(name,max_bytes=max_bytes)
            for count,chunk in enumerate(chunks,1):
                if max_chunks is not None and count>max_chunks:raise ValueError('Storage chunk count exceeded')
                yield chunk
        stream=combined()
        try:return self.put_stream(name,stream,max_bytes=max_bytes)
        finally:stream.close()

    def append(self, name, data, *, max_bytes=10485760):
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("Expected bytes")
        return self.append_stream(name, (data,), max_bytes=max_bytes)

    def prepend(self, name, data, *, max_bytes=10485760):
        """Atomically prepend bytes within a total output budget."""
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("Expected bytes")
        if type(max_bytes) is not int or not 0 <= max_bytes <= 2**31-2:
            raise ValueError("Invalid prepend budget")
        size=data.nbytes if isinstance(data,memoryview) else len(data)
        if size>max_bytes:raise ValueError("Storage byte limit exceeded")
        data=bytes(data)
        if len(data)>max_bytes:raise ValueError("Storage byte limit exceeded")
        def combined():
            yield data
            if self.exists(name):
                yield from self.iter_chunks(name)
        stream=combined()
        try:return self.put_stream(name,stream,max_bytes=max_bytes)
        finally:stream.close()

    def append_text(self, name, text, *, max_bytes=10485760):
        if not isinstance(text, str):
            raise TypeError("Expected text")
        return self.append(name, text.encode("utf-8"), max_bytes=max_bytes)

    def prepend_text(self, name, text, *, max_bytes=10485760):
        if not isinstance(text, str):
            raise TypeError("Expected text")
        return self.prepend(name, text.encode("utf-8"), max_bytes=max_bytes)

    def get(self, name):
        with self.open_read(name) as stream:
            return stream.read()

    def checksum(self,name,*,max_bytes=None):
        """Compute a streamed SHA-256 checksum under an optional byte budget."""
        import hashlib
        result=hashlib.sha256()
        for chunk in self.iter_chunks(name,max_bytes=max_bytes):
            result.update(chunk)
        return result.hexdigest()

    def matches_checksum(self,name,expected,*,max_bytes=None):
        """Verify a SHA-256 hex digest using streamed file hashing."""
        import hmac,re
        if not isinstance(expected,str) or not re.fullmatch(r"[A-Fa-f0-9]{64}",expected):
            raise ValueError("Invalid SHA-256 checksum")
        return hmac.compare_digest(self.checksum(name,max_bytes=max_bytes),expected.lower())

    def get_bounded(self,name,*,max_bytes):
        if type(max_bytes) is not int or not 0<=max_bytes<=2**31-2:raise ValueError("Invalid byte budget")
        with self.open_read(name) as stream:
            data=stream.read(max_bytes+1)
        if len(data)>max_bytes:raise ValueError("Storage byte limit exceeded")
        return data

    def read_range(self,name,offset,length):
        """Read at most length bytes from an explicit nonnegative offset."""
        if type(offset) is not int or not 0<=offset<2**63 or type(length) is not int or not 0<=length<=16*1024*1024:
            raise ValueError("Invalid read range")
        with self.open_read(name) as stream:
            stream.seek(offset)
            return stream.read(length)

    def read_ranges(self, name, ranges, *, max_bytes=16777216):
        """Read ordered byte ranges with a combined allocation budget."""
        if type(max_bytes) is not int or not 0 <= max_bytes <= 67108864:
            raise ValueError("Invalid byte budget")
        if not isinstance(ranges, (list, tuple)) or len(ranges) > 100:
            raise ValueError("Invalid range selection")
        prepared = []
        total = 0
        for pair in ranges:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise ValueError("Invalid read range")
            offset, length = pair
            if type(offset) is not int or not 0 <= offset < 2**63 or type(length) is not int or not 0 <= length <= 16777216:
                raise ValueError("Invalid read range")
            total += length
            if total > max_bytes:
                raise ValueError("Storage byte limit exceeded")
            prepared.append((offset, length))
        result = []
        with self.open_read(name) as stream:
            for offset, length in prepared:
                stream.seek(offset)
                result.append(stream.read(length))
        return tuple(result)

    def put_json(self,name,value,*,max_bytes=1024*1024,overwrite=True,max_depth=64,max_nodes=None):
        """Write strict UTF-8 JSON atomically under the storage byte budget."""
        import json
        if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte limit")
        if type(max_depth) is not int or not 1<=max_depth<=128:raise ValueError("Invalid JSON budget")
        if max_nodes is not None and (type(max_nodes) is not int or max_nodes<1):raise ValueError("Invalid JSON node budget")
        remaining=max_bytes
        nodes=0
        def validate(item,depth):
            nonlocal remaining,nodes
            nodes+=1
            if max_nodes is not None and (nodes>max_nodes or (isinstance(item,(dict,list,tuple)) and len(item)>max_nodes-nodes)):
                raise ValueError("JSON exceeds node budget")
            if depth>max_depth:raise ValueError("JSON exceeds depth budget")
            remaining-=1
            if remaining<0:raise ValueError("Storage byte limit exceeded")
            if isinstance(item,(dict,list,tuple)) and len(item)>remaining:
                raise ValueError("Storage byte limit exceeded")
            if isinstance(item,dict):
                for key,child in item.items():
                    if not isinstance(key,str):raise ValueError("Expected JSON object keys")
                    validate(child,depth+1)
            elif isinstance(item,(tuple,list)):
                for child in item:validate(child,depth+1)
        validate(value,0)
        encoder=json.JSONEncoder(ensure_ascii=False,allow_nan=False,separators=(",",":"))
        chunks=(part.encode("utf-8") for part in encoder.iterencode(value))
        return self.put_stream(name,chunks,max_bytes=max_bytes,overwrite=overwrite)

    def put_text(self,name,text,*,max_bytes=1024*1024,overwrite=True):
        """Write UTF-8 text using atomic bounded storage publication."""
        if not isinstance(text,str):raise TypeError("Expected text")
        if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte limit")
        if len(text)>max_bytes:raise ValueError("Storage byte limit exceeded")
        return self.put_stream(name,(text.encode("utf-8"),),max_bytes=max_bytes,overwrite=overwrite)

    def get_json(self,name,*,max_bytes=1024*1024,max_depth=64,max_nodes=None):
        """Read bounded JSON with strict Unicode, numeric and nesting validation."""
        from .json_serialization import strict_loads
        if type(max_depth) is not int or not 1<=max_depth<=128:
            raise ValueError("Invalid JSON budget")
        if max_nodes is not None and (type(max_nodes) is not int or max_nodes<1):raise ValueError("Invalid JSON node budget")
        return strict_loads(self.get_bounded(name,max_bytes=max_bytes),max_bytes=max_bytes,max_depth=max_depth,max_nodes=max_nodes)

    def get_text(self,name,*,max_bytes=1024*1024):
        """Read a bounded local file as strict UTF-8."""
        return self.get_bounded(name,max_bytes=max_bytes).decode("utf-8",errors="strict")

    def read_tail(self,name,length):
        """Read up to length bytes from the end of a local file."""
        if type(length) is not int or not 0<=length<=16*1024*1024:
            raise ValueError("Invalid tail length")
        with self.open_read(name) as stream:
            size=stream.seek(0,os.SEEK_END)
            stream.seek(max(0,size-length))
            return stream.read(length)

    def iter_chunks(self,name,*,chunk_size=65536,max_bytes=None):
        """Yield file bytes in bounded chunks; close the stream on iterator close."""
        if type(chunk_size) is not int or not 1<=chunk_size<=1024*1024:
            raise ValueError("Invalid storage chunk size")
        if max_bytes is not None and (type(max_bytes) is not int or max_bytes<0):
            raise ValueError("Invalid byte limit")
        total=0
        with self.open_read(name) as stream:
            while True:
                allowance=chunk_size if max_bytes is None else min(chunk_size,max_bytes-total+1)
                chunk=stream.read(allowance)
                if not chunk:return
                total+=len(chunk)
                if max_bytes is not None and total>max_bytes:raise ValueError("Storage byte limit exceeded")
                yield chunk

    def open_read(self, name):
        path=self.path(name)
        if not path.is_file():raise FileNotFoundError(name)
        return path.open('rb')

    def exists(self, name):
        return self.path(name).is_file()

    def metadata(self, name):
        path = self.path(name)
        if not path.is_file():
            raise FileNotFoundError(name)
        info = path.stat()
        return {'size': info.st_size, 'modified_at': info.st_mtime}

    def size(self,name):
        """Return the stored file's byte size without reading its contents."""
        return self.metadata(name)["size"]

    def copy(self, source, destination, *, overwrite=True, max_bytes=None):
        if type(overwrite) is not bool:raise ValueError("Expected boolean overwrite policy")
        if max_bytes is not None and (type(max_bytes) is not int or max_bytes<0):
            raise ValueError("Invalid byte limit")
        stream=self.iter_chunks(source,max_bytes=max_bytes)
        try:return self.put_stream(destination,stream,overwrite=overwrite,max_bytes=max_bytes)
        finally:stream.close()

    def copy_verified(self,source,destination,expected,*,max_bytes=None,overwrite=False,expected_size=None):
        """Publish a copy only when its streamed SHA-256 matches."""
        import hashlib,hmac,re
        if not isinstance(expected,str) or not re.fullmatch(r"[A-Fa-f0-9]{64}",expected):
            raise ValueError("Invalid SHA-256 checksum")
        if expected_size is not None and (type(expected_size) is not int or expected_size<0 or (max_bytes is not None and (type(max_bytes) is not int or expected_size>max_bytes))):
            raise ValueError("Invalid expected size")
        if max_bytes is not None and (type(max_bytes) is not int or max_bytes<0):raise ValueError("Invalid byte limit")
        digest=hashlib.sha256()
        def chunks():
            size=0
            with self.open_read(source) as stream:
                while True:
                    allowance=65536
                    if max_bytes is not None:allowance=min(allowance,max_bytes-size+1)
                    if expected_size is not None:allowance=min(allowance,expected_size-size+1)
                    chunk=stream.read(allowance)
                    if not chunk:break
                    size+=len(chunk)
                    if max_bytes is not None and size>max_bytes:raise ValueError("Storage byte limit exceeded")
                    if expected_size is not None and size>expected_size:raise ValueError("Storage size mismatch")
                    digest.update(chunk)
                    yield chunk
            if expected_size is not None and size!=expected_size:raise ValueError("Storage size mismatch")
            if not hmac.compare_digest(digest.hexdigest(),expected.lower()):
                raise ValueError("Storage checksum mismatch")
        stream=chunks()
        try:return self.put_stream(destination,stream,max_bytes=max_bytes,overwrite=overwrite)
        finally:stream.close()

    def put_verified(self,name,chunks,expected,*,max_bytes,overwrite=False,expected_size=None,max_chunks=None):
        import hashlib,hmac,re
        if not isinstance(expected,str) or not re.fullmatch(r"[A-Fa-f0-9]{64}",expected):raise ValueError("Invalid SHA-256")
        if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte limit")
        if expected_size is not None and (type(expected_size) is not int or not 0<=expected_size<=max_bytes):
            raise ValueError("Invalid expected size")
        if max_chunks is not None and (type(max_chunks) is not int or max_chunks<1):raise ValueError('Invalid chunk count budget')
        digest=hashlib.sha256()
        def verified():
            size=0
            for chunk in chunks:
                if not isinstance(chunk,(bytes,bytearray,memoryview)):raise TypeError("Expected byte chunks")
                length=chunk.nbytes if isinstance(chunk,memoryview) else len(chunk)
                if size+length>max_bytes:raise ValueError('Storage byte limit exceeded')
                if expected_size is not None and size+length>expected_size:raise ValueError('Storage size mismatch')
                chunk=bytes(chunk)
                size+=len(chunk)
                if expected_size is not None and size>expected_size:raise ValueError("Storage size mismatch")
                digest.update(chunk)
                yield chunk
            if expected_size is not None and size!=expected_size:raise ValueError("Storage size mismatch")
            if not hmac.compare_digest(digest.hexdigest(),expected.lower()):raise ValueError("Storage checksum mismatch")
        stream=verified()
        try:return self.put_stream(name,stream,max_bytes=max_bytes,overwrite=overwrite,max_chunks=max_chunks)
        finally:stream.close()

    def _selected_paths(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>500 or any(not isinstance(name,str) for name in names):raise ValueError("Invalid file selection")
        paths=[self.path(name) for name in names]
        if len(set(paths))!=len(paths):raise ValueError("Duplicate storage paths")
        return paths

    def exists_many(self,names):
        return {name:path.is_file() for name,path in zip(names,self._selected_paths(names))}

    def metadata_many(self,names):
        names=self._selected_names_for_stats(names)
        return {name:self.metadata(name) for name in names}

    def checksum_many(self,names,*,max_bytes=None,max_file_bytes=None):
        """Hash selected files with optional combined and individual read budgets."""
        if max_bytes is not None and (type(max_bytes) is not int or max_bytes < 0):
            raise ValueError("Invalid byte limit")
        if max_file_bytes is not None and (type(max_file_bytes) is not int or max_file_bytes < 0):
            raise ValueError("Invalid per-file byte budget")
        names=self._selected_names_for_stats(names)
        if max_bytes is None:
            return {name:self.checksum(name,max_bytes=max_file_bytes) for name in names}
        if not names:
            return {}
        manifest=self.digest_manifest(names,max_bytes=max_bytes,max_file_bytes=max_file_bytes)
        return {name:manifest[name]["sha256"] for name in names}

    def get_many(self,names,*,max_bytes,max_file_bytes=None):
        if type(max_bytes) is not int or not 0<=max_bytes<=64*1024*1024:raise ValueError("Invalid total byte budget")
        if max_file_bytes is not None and (type(max_file_bytes) is not int or max_file_bytes < 0):
            raise ValueError("Invalid per-file byte budget")
        names=self._selected_names_for_stats(names)
        result={}
        for name in names:
            limit=max_bytes if max_file_bytes is None else min(max_bytes,max_file_bytes)
            data=self.get_bounded(name,max_bytes=limit)
            result[name]=data
            max_bytes-=len(data)
        return result

    def total_size(self,names):
        return sum(self.size(name) for name in self._selected_names_for_stats(names))

    def _selected_names_for_stats(self,names):
        self._selected_paths(names)
        return tuple(names)

    def missing_files(self,names):
        return [name for name,exists in self.exists_many(names).items() if not exists]

    def existing_files(self,names):
        return [name for name,exists in self.exists_many(names).items() if exists]

    def get_text_many(self,names,*,max_bytes):
        return {name:value.decode("utf-8") for name,value in self.get_many(names,max_bytes=max_bytes).items()}

    def read_head(self,name,length):
        return self.read_range(name,0,length)

    def move(self, source, destination, *, overwrite=True):
        if type(overwrite) is not bool:raise ValueError("Invalid overwrite policy")
        source = self.path(source)
        destination = self.path(destination)
        if not source.is_file():
            raise FileNotFoundError(source)
        if source == destination:
            return
        destination.parent.mkdir(parents=True, exist_ok=True)
        if overwrite:os.replace(source,destination)
        else:
            os.link(source,destination)
            source.unlink()

    def files(self, directory=None,*,recursive=True):
        if type(recursive) is not bool:raise ValueError("Invalid recursion policy")
        root = self.root if directory is None else self.path(directory)
        if not root.is_dir():
            raise NotADirectoryError(root)
        result = []
        for parent, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [name for name in dirs if not name.startswith(".pyweb-upload-") and not (Path(parent) / name).is_symlink()] if recursive else []
            for name in files:
                path = Path(parent) / name
                if not name.startswith('.pyweb-upload-') and not path.is_symlink() and path.is_file():
                    result.append(path.relative_to(self.root).as_posix())
        return sorted(result)

    def directory_exists(self,name):
        """Check whether a validated storage path refers to a directory."""
        return self.path(name).is_dir()

    def make_directory(self,name,*,parents=True):
        if type(parents) is not bool:raise ValueError("Invalid parents policy")
        path=self.path(name)
        path.mkdir(parents=parents,exist_ok=True)

    def remove_directory(self,name):
        """Remove an empty directory without recursively deleting files."""
        self.path(name).rmdir()

    def directories(self,directory=None,*,recursive=False):
        """List real directories relative to the storage root."""
        if type(recursive) is not bool:raise ValueError("Invalid recursion policy")
        root=self.root if directory is None else self.path(directory)
        if not root.is_dir():raise NotADirectoryError(root)
        result=[]
        for parent,dirs,_ in os.walk(root,followlinks=False):
            dirs[:]=[name for name in dirs if not name.startswith(".pyweb-upload-") and not (Path(parent)/name).is_symlink()]
            result.extend((Path(parent)/name).relative_to(self.root).as_posix() for name in dirs)
            if not recursive:break
        return sorted(result)

    def delete_many(self,names):
        """Preflight all paths before deleting any file."""
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=500:
            raise ValueError("Invalid file selection")
        paths=[self.path(name) for name in names]
        if len(set(paths))!=len(paths) or any(path.is_dir() for path in paths):
            raise ValueError("Invalid file selection")
        removed=0
        for path in paths:
            try:path.unlink();removed+=1
            except FileNotFoundError:pass
        return removed

    def delete(self, name):
        self.path(name).unlink(missing_ok=True)

    def put_lines(self,name,lines,*,max_bytes=1048576,overwrite=True,max_lines=None,max_line_bytes=None):
        if max_lines is not None and (type(max_lines) is not int or max_lines<1):raise ValueError("Invalid line count budget")
        if max_line_bytes is not None and (type(max_line_bytes) is not int or max_line_bytes<1):raise ValueError("Invalid line budget")
        if isinstance(lines,(str,bytes,bytearray,dict)):raise ValueError("Expected line iterable")
        try:lines=iter(lines)
        except TypeError:raise ValueError("Expected line iterable") from None
        def chunks():
            for count,line in enumerate(lines,1):
                if max_lines is not None and count>max_lines:raise ValueError("Too many lines")
                if not isinstance(line,str) or '\n' in line or '\r' in line: raise ValueError('Expected one text line')
                raw=(line+'\n').encode('utf-8')
                if max_line_bytes is not None and len(raw)>max_line_bytes:raise ValueError("Storage line exceeds budget")
                yield raw
        stream=chunks()
        try:return self.put_stream(name,stream,max_bytes=max_bytes,overwrite=overwrite)
        finally:stream.close()

    def get_lines(self,name,*,max_bytes=1048576):
        text = self.get_text(name,max_bytes=max_bytes)
        if not text:
            return []
        lines = text.split("\n")
        if lines[-1] == "":
            lines.pop()
        return [line.removesuffix("\r") for line in lines]

    def iter_lines(self,name,*,max_line_bytes=65536,max_file_bytes=None,max_lines=None):
        if type(max_line_bytes) is not int or not 1<=max_line_bytes<=16*1048576: raise ValueError('Invalid line budget')
        if max_file_bytes is not None and (type(max_file_bytes) is not int or max_file_bytes<0):
            raise ValueError("Invalid file byte budget")
        if max_lines is not None and (type(max_lines) is not int or max_lines<1):raise ValueError("Invalid line count budget")
        total=0
        count=0
        with self.open_read(name) as stream:
            while True:
                allowance=max_line_bytes
                if max_file_bytes is not None:allowance=min(allowance,max_file_bytes-total)
                line=stream.readline(allowance+1)
                if not line: return
                count+=1
                if max_lines is not None and count>max_lines:raise ValueError("Too many physical lines")
                if len(line)>max_line_bytes: raise ValueError('Storage line exceeds budget')
                total+=len(line)
                if max_file_bytes is not None and total>max_file_bytes:
                    raise ValueError("Storage file byte budget exceeded")
                yield line.decode('utf-8').removesuffix('\n').removesuffix('\r')

    def put_json_lines(self,name,records,*,max_bytes=1048576,overwrite=True,max_records=100000,max_line_bytes=16*1048576,max_depth=64,max_nodes=None):
        from .json_serialization import dumps,strict_loads
        if type(max_records) is not int or not 1<=max_records<=100000:raise ValueError("Invalid record budget")
        if type(max_line_bytes) is not int or not 1<=max_line_bytes<=16*1048576:raise ValueError("Invalid line budget")
        if type(max_depth) is not int or not 1<=max_depth<=128:raise ValueError("Invalid JSON budget")
        if max_nodes is not None and (type(max_nodes) is not int or max_nodes<1):raise ValueError("Invalid JSON node budget")
        if isinstance(records,(str,bytes,bytearray,dict)):raise ValueError("Expected record iterable")
        try:records=iter(records)
        except TypeError:raise ValueError("Expected record iterable") from None
        def lines():
            for count,record in enumerate(records,1):
                if count>max_records:raise ValueError("Too many records")
                raw=dumps(record)
                if len(raw.encode("utf-8"))+1>max_line_bytes:raise ValueError("Storage line exceeds budget")
                strict_loads(raw,max_bytes=max_line_bytes,max_depth=max_depth,max_nodes=max_nodes)
                yield raw
        stream=lines()
        try:return self.put_lines(name,stream,max_bytes=max_bytes,overwrite=overwrite)
        finally:stream.close()

    def get_json_lines(self,name,*,max_records=1000,max_bytes=1048576,max_depth=64,max_nodes=None):
        from .json_serialization import strict_lines
        if type(max_depth) is not int or not 1<=max_depth<=128:raise ValueError("Invalid JSON budget")
        if max_nodes is not None and (type(max_nodes) is not int or max_nodes<1):raise ValueError("Invalid JSON node budget")
        if type(max_records) is not int or max_records<1:raise ValueError("Invalid record budget")
        return strict_lines(self.get_text(name,max_bytes=max_bytes),max_records=max_records,max_bytes=max_bytes,max_depth=max_depth,max_nodes=max_nodes)

    def iter_json_lines(self,name,*,max_line_bytes=65536,max_records=1000,max_bytes=None,max_depth=64,max_file_bytes=None,max_nodes=None,max_lines=None):
        """Stream JSON records under per-line, optional total-content and depth budgets."""
        from .json_serialization import strict_loads
        if type(max_records) is not int or not 1<=max_records<=100000: raise ValueError('Invalid record budget')
        if max_bytes is not None and (type(max_bytes) is not int or max_bytes<1):raise ValueError("Invalid byte budget")
        if type(max_depth) is not int or not 1<=max_depth<=128:raise ValueError("Invalid JSON budget")
        if max_nodes is not None and (type(max_nodes) is not int or max_nodes<1):raise ValueError("Invalid JSON node budget")
        count=0
        total=0
        lines=self.iter_lines(name,max_line_bytes=max_line_bytes,max_file_bytes=max_file_bytes,max_lines=max_lines)
        try:
            for line in lines:
                total+=len(line.encode("utf-8"))
                if max_bytes is not None and total>max_bytes:raise ValueError("JSON lines byte budget exceeded")
                if not line.strip():continue
                count+=1
                if count>max_records:raise ValueError('Too many records')
                yield strict_loads(line,max_bytes=max_line_bytes,max_depth=max_depth,max_nodes=max_nodes)
        finally:lines.close()

    def count_lines(self,name,*,max_line_bytes=65536,max_lines=100000):
        if type(max_lines) is not int or max_lines<1: raise ValueError('Invalid line count budget')
        count=0
        lines=self.iter_lines(name,max_line_bytes=max_line_bytes)
        try:
            for _ in lines:
                count+=1
                if count>max_lines:raise ValueError('Too many lines')
            return count
        finally:lines.close()

    def read_line(self,name,index,*,max_line_bytes=65536):
        if type(index) is not int or not 0<=index<100000: raise ValueError('Invalid line index')
        from itertools import islice
        lines=self.iter_lines(name,max_line_bytes=max_line_bytes)
        try:return next(islice(lines,index,index+1),None)
        finally:lines.close()

    def is_empty_file(self,name):
        return self.size(name)==0

    def same_content(self,left,right):
        return self.size(left)==self.size(right) and self.checksum(left)==self.checksum(right)

    def line_slice(self,name,start,stop,*,max_line_bytes=65536):
        from itertools import islice
        if type(start) is not int or type(stop) is not int or not 0<=start<=stop<=100000: raise ValueError('Invalid line slice')
        lines=self.iter_lines(name,max_line_bytes=max_line_bytes)
        try:return list(islice(lines,start,stop))
        finally:lines.close()

    def line_head(self,name,count,*,max_line_bytes=65536):
        return self.line_slice(name,0,count,max_line_bytes=max_line_bytes)

    def line_tail(self,name,count,*,max_line_bytes=65536,max_lines=100000):
        from collections import deque
        if type(count) is not int or type(max_lines) is not int or not 0<=count<=10000 or not 1<=max_lines<=100000: raise ValueError('Invalid line budget')
        result=deque(maxlen=count)
        for i,line in enumerate(self.iter_lines(name,max_line_bytes=max_line_bytes),1):
            if i>max_lines: raise ValueError('Line budget exceeded')
            result.append(line)
        return list(result)

    def find_line(self,name,predicate,*,max_line_bytes=65536,max_lines=100000):
        from .orm_tools import sync_call
        if not callable(predicate) or type(max_lines) is not int or not 1<=max_lines<=100000: raise ValueError('Invalid search policy')
        lines=self.iter_lines(name,max_line_bytes=max_line_bytes)
        try:
            for i,line in enumerate(lines):
                if i>=max_lines: raise ValueError('Line budget exceeded')
                if sync_call(predicate,line) is True: return i,line
            return None
        finally:lines.close()

    def has_line(self,name,value,**options):
        if not isinstance(value,str): raise TypeError('Expected line')
        return self.find_line(name,lambda line:line==value,**options) is not None

    def matching_lines(self,name,predicate,*,limit=1000,max_line_bytes=65536,max_lines=100000,max_bytes=None):
        if max_bytes is not None and (type(max_bytes) is not int or max_bytes < 0):
            raise ValueError("Invalid byte budget")
        total = 0
        from .orm_tools import sync_call
        if not callable(predicate) or type(limit) is not int or not 1<=limit<=1000 or type(max_lines) is not int or not 1<=max_lines<=100000: raise ValueError('Invalid search policy')
        result=[]
        lines=self.iter_lines(name,max_line_bytes=max_line_bytes)
        try:
            for i,line in enumerate(lines):
                if i>=max_lines: raise ValueError('Line budget exceeded')
                if sync_call(predicate,line) is True:
                    if max_bytes is not None:
                        total += len(line.encode("utf-8"))
                        if total > max_bytes:
                            raise ValueError("Matching line byte budget exceeded")
                    result.append((i,line))
                    if len(result)>=limit: break
            return tuple(result)
        finally:lines.close()

    def line_count_matching(self,name,predicate,*,max_line_bytes=65536,max_lines=100000):
        from .orm_tools import sync_call
        if not callable(predicate) or type(max_lines) is not int or not 1<=max_lines<=100000: raise ValueError('Invalid line policy')
        count=0
        lines=self.iter_lines(name,max_line_bytes=max_line_bytes)
        try:
            for i,line in enumerate(lines):
                if i>=max_lines: raise ValueError('Line budget exceeded')
                count+=sync_call(predicate,line) is True
            return count
        finally:lines.close()

    def line_batches(self,name,size,*,max_line_bytes=65536):
        from itertools import islice
        if type(size) is not int or not 1<=size<=1000: raise ValueError('Invalid batch size')
        lines=self.iter_lines(name,max_line_bytes=max_line_bytes)
        try:
            while batch:=tuple(islice(lines,size)): yield batch
        finally: lines.close()

    def json_line_at(self,name,index,*,max_line_bytes=65536):
        from itertools import islice
        if type(index) is not int or not 0<=index<100000: raise ValueError('Invalid record index')
        records=self.iter_json_lines(name,max_line_bytes=max_line_bytes,max_records=100000)
        try: return next(islice(records,index,index+1))
        except StopIteration: raise IndexError(index) from None
        finally: records.close()

    def line_inventory(self,name,*,max_line_bytes=65536,max_lines=100000):
        if type(max_lines) is not int or not 1<=max_lines<=100000: raise ValueError('Invalid line budget')
        count=blank=longest=0
        lines=self.iter_lines(name,max_line_bytes=max_line_bytes)
        try:
            for line in lines:
                count+=1
                if count>max_lines:raise ValueError('Line budget exceeded')
                blank+=not bool(line.strip());longest=max(longest,len(line.encode('utf-8')))
            return {'count':count,'blank':blank,'longest_bytes':longest}
        finally:lines.close()

    def extension(self, name):
        return self.path(name).suffix.removeprefix(".").lower()

    def mime_type(self, name):
        import mimetypes
        path = self.path(name)
        if not path.is_file():
            raise FileNotFoundError(name)
        return mimetypes.guess_type(path.name)[0] or "application/octet-stream"

    def last_modified(self, name):
        from datetime import datetime, timezone
        return datetime.fromtimestamp(self.metadata(name)["modified_at"], tz=timezone.utc)

    def matches_size(self, name, expected):
        if type(expected) is not int or expected < 0:
            raise ValueError("Invalid expected size")
        return self.size(name) == expected

    def starts_with_bytes(self, name, prefix):
        if not isinstance(prefix, bytes) or len(prefix) > 1048576:
            raise ValueError("Invalid prefix")
        return self.read_head(name, len(prefix)) == prefix

    def ends_with_bytes(self, name, suffix):
        if not isinstance(suffix, bytes) or len(suffix) > 1048576:
            raise ValueError("Invalid suffix")
        return self.read_tail(name, len(suffix)) == suffix

    def find_bytes(self, name, needle, *, max_bytes=1048576):
        if not isinstance(needle, bytes) or not needle:
            raise ValueError("Invalid search bytes")
        return self.get_bounded(name, max_bytes=max_bytes).find(needle)

    def copy_slice(self, source, destination, offset, length, *, overwrite=False):
        data = self.read_range(source, offset, length)
        return self.put_stream(destination, (data,), max_bytes=length, overwrite=overwrite)

    def concatenate_files(self, names, destination, *, max_bytes, overwrite=False, max_source_bytes=None, separator=b""):
        """Atomically concatenate files with bounded optional separators."""
        if not isinstance(names, (list, tuple)) or not 1 <= len(names) <= 100 or type(max_bytes) is not int or max_bytes < 0:
            raise ValueError("Invalid concatenation")
        if max_source_bytes is not None and (type(max_source_bytes) is not int or max_source_bytes < 0):
            raise ValueError("Invalid source byte budget")
        if not isinstance(separator, bytes):
            raise TypeError("Expected byte separator")
        names = tuple(names)
        separator_bytes = len(separator) * (len(names) - 1)
        if separator_bytes > max_bytes:
            raise ValueError("Storage byte limit exceeded")
        paths = [self.path(name) for name in names]
        target = self.path(destination)
        if target in paths:
            raise ValueError("Destination overlaps source")
        def chunks():
            remaining = max_bytes - separator_bytes
            for index, name in enumerate(names):
                if index and separator:
                    yield separator
                limit = remaining if max_source_bytes is None else min(remaining, max_source_bytes)
                for chunk in self.iter_chunks(name, max_bytes=limit):
                    remaining -= len(chunk)
                    yield chunk
        stream=chunks()
        try:return self.put_stream(destination,stream,max_bytes=max_bytes,overwrite=overwrite)
        finally:stream.close()

    def file_manifest(self, names, *, maximum_bytes=10485760, max_file_bytes=None):
        if type(maximum_bytes) is not int or maximum_bytes < 0:
            raise ValueError("Invalid byte budget")
        if max_file_bytes is not None and (type(max_file_bytes) is not int or max_file_bytes < 0):
            raise ValueError("Invalid per-file byte budget")
        self._selected_paths(names)
        if not names:return {}
        return self.digest_manifest(names,max_bytes=maximum_bytes,max_file_bytes=max_file_bytes)

    def changes(self, **options):
        """Create an independent bounded local disk change observer."""
        from .storage_polling_changes import StorageChanges
        return StorageChanges(self, **options)

    def digest_manifest(self, names, *, max_bytes=10485760, max_file_bytes=None):
        """Hash selected files incrementally under a combined read budget."""
        import hashlib
        if type(max_bytes) is not int or max_bytes < 0:
            raise ValueError("Invalid manifest budget")
        if max_file_bytes is not None and (type(max_file_bytes) is not int or max_file_bytes < 0):
            raise ValueError("Invalid per-file byte budget")
        if not isinstance(names, (list, tuple)) or not 1 <= len(names) <= 500:
            raise ValueError("Invalid file selection")
        paths = [self.path(name) for name in names]
        if len(set(paths)) != len(paths):
            raise ValueError("Duplicate file path")
        total = 0
        manifest = {}
        for name in names:
            digest = hashlib.sha256()
            size = 0
            with self.open_read(name) as stream:
                while True:
                    allowance = min(65536, max_bytes - total + 1)
                    if max_file_bytes is not None:
                        allowance = min(allowance, max_file_bytes - size + 1)
                    chunk = stream.read(allowance)
                    if not chunk:
                        break
                    if max_file_bytes is not None and size + len(chunk) > max_file_bytes:
                        raise ValueError("Manifest per-file byte budget exceeded")
                    total += len(chunk)
                    if total > max_bytes:
                        raise ValueError("Manifest byte budget exceeded")
                    size += len(chunk)
                    digest.update(chunk)
            manifest[os.fspath(name)] = {"size": size, "sha256": digest.hexdigest()}
        return manifest

    def verify_manifest(self, manifest, *, max_bytes=10485760, max_file_bytes=None):
        """Verify expected file sizes and SHA-256 digests without reading entire files into memory."""
        import re
        import hmac
        if not isinstance(manifest, dict) or not 1 <= len(manifest) <= 500:
            raise ValueError("Invalid manifest")
        if type(max_bytes) is not int or max_bytes < 0:
            raise ValueError("Invalid byte budget")
        if max_file_bytes is not None and (type(max_file_bytes) is not int or max_file_bytes < 0):
            raise ValueError("Invalid per-file byte budget")
        for name, entry in manifest.items():
            if not isinstance(name, str) or not isinstance(entry, dict) or set(entry) != {"size", "sha256"} or (
                type(entry["size"]) is not int or entry["size"] < 0 or not isinstance(entry["sha256"], str)
                or not re.fullmatch(r"[0-9a-fA-F]{64}", entry["sha256"])
            ):
                raise ValueError("Invalid manifest entry")
        paths = [self.path(name) for name in manifest]
        if len(set(paths)) != len(paths):
            raise ValueError("Duplicate file path")
        present = [name for name in manifest if self.exists(name)]
        actual = self.digest_manifest(present, max_bytes=max_bytes, max_file_bytes=max_file_bytes) if present else {}
        return {name: ("missing" if name not in actual else "verified"
                       if actual[name]["size"] == entry["size"] and hmac.compare_digest(
                           actual[name]["sha256"], entry["sha256"].lower()) else "modified")
                for name, entry in manifest.items()}


    def find_bytes_streaming(self, name, needle, *, max_bytes=10485760):
        """Find the first byte offset in a bounded stream, including chunk boundaries."""
        if not isinstance(needle, bytes) or not 1 <= len(needle) <= 65536:
            raise ValueError("Invalid search bytes")
        if type(max_bytes) is not int or max_bytes < 0:
            raise ValueError("Invalid search budget")
        total = 0
        tail = b""
        with self.open_read(name) as stream:
            while total < max_bytes:
                chunk = stream.read(min(65536, max_bytes-total))
                if not chunk:
                    return -1
                combined = tail + chunk
                offset = combined.find(needle)
                if offset >= 0:
                    return total - len(tail) + offset
                total += len(chunk)
                tail = combined[-(len(needle)-1):] if len(needle) > 1 else b""
        return -1

    def transform_json(self, name, callback, *, max_bytes=1048576):
        """Read, transform, and atomically publish JSON; coordinate concurrent writers externally."""
        from .orm_tools import sync_call
        if not callable(callback) or type(max_bytes) is not int or not 1<=max_bytes<=16777216:
            raise ValueError("Invalid JSON transformation")
        original = self.get_json(name,max_bytes=max_bytes)
        updated = sync_call(callback,original)
        self.put_json(name,updated,max_bytes=max_bytes)
        return updated

    def patch_json(self, name, operations, *, max_bytes=1048576, max_operations=100):
        """Apply a bounded JSON patch before atomically publishing the result."""
        from .json_serialization import apply_json_patch
        return self.transform_json(name, lambda value: apply_json_patch(
            value, operations, max_bytes=max_bytes, max_operations=max_operations),
            max_bytes=max_bytes)

    def compare_exchange_json(self, name, expected, replacement, *, max_bytes=1048576):
        """Compare JSON content before atomic publication; external locking is required for concurrent writers."""
        from .json_serialization import json_equal
        current=self.get_json(name,max_bytes=max_bytes)
        if not json_equal(current,expected):
            return False
        self.put_json(name,replacement,max_bytes=max_bytes)
        return True
