"""Bounded AES-GCM storage adapter. Keys are supplied by the application."""
import io
import os
import re
from types import MappingProxyType

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .filesystem_object_key_policy import object_key

_MAGIC = b"PWED1"
_ID = re.compile(r"[A-Za-z0-9_-]{1,32}")
_OVERHEAD = len(_MAGIC) + 1 + 32 + 12 + 16


class EncryptedDisk:
    """Protect contents, not filenames or object sizes.

    The underlying disk must implement atomic put_stream and bounded open_read.
    Callers are responsible for object authorization and concurrent writes.
    """

    def __init__(self, disk, keys, *, active_key, max_bytes=1048576, namespace="default"):
        if not isinstance(keys, dict) or not 1 <= len(keys) <= 16:
            raise ValueError("Invalid key inventory")
        if any(not isinstance(k, str) or not _ID.fullmatch(k) or
               type(v) is not bytes or len(v) != 32 for k, v in keys.items()):
            raise ValueError("Invalid AES-256 key")
        if not isinstance(active_key, str) or active_key not in keys:
            raise ValueError("Unknown active key")
        if type(max_bytes) is not int or not 1 <= max_bytes <= 16 * 1024 * 1024:
            raise ValueError("Invalid plaintext budget")
        if not isinstance(namespace, str) or not _ID.fullmatch(namespace):
            raise ValueError("Invalid storage namespace")
        if any(not callable(getattr(disk, name, None))
               for name in ("put_stream", "open_read", "delete", "exists")):
            raise TypeError("Unsupported storage disk")
        self._disk = disk
        self._keys = MappingProxyType({k: AESGCM(v) for k, v in keys.items()})
        self.active_key = active_key
        self.max_bytes = max_bytes
        self._namespace = namespace.encode("ascii")

    def _aad(self, name, header):
        return header + b"\x00" + self._namespace + b"\x00" + object_key(name).encode("ascii")

    def put(self, name, data, *, overwrite=True):
        if type(data) is not bytes:
            raise TypeError("Expected bytes")
        return self.put_stream(name, (data,), overwrite=overwrite)

    def put_stream(self, name, chunks, *, overwrite=True, max_bytes=None):
        object_key(name)
        if type(overwrite) is not bool:
            raise ValueError("Invalid overwrite policy")
        if max_bytes is None:
            max_bytes = self.max_bytes
        if type(max_bytes) is not int or not 0 <= max_bytes <= self.max_bytes:
            raise ValueError("Invalid plaintext budget")
        data = bytearray()
        for i, chunk in enumerate(chunks):
            if i >= 100000 or type(chunk) is not bytes or len(data) + len(chunk) > max_bytes:
                raise ValueError("Invalid or excessive plaintext")
            data.extend(chunk)
        key_id = self.active_key.encode("ascii")
        header = _MAGIC + bytes([len(key_id)]) + key_id
        nonce = os.urandom(12)
        cipher = self._keys[self.active_key].encrypt(nonce, bytes(data), self._aad(name, header))
        envelope = header + nonce + cipher
        self._disk.put_stream(name, (envelope,), max_bytes=max_bytes + _OVERHEAD, overwrite=overwrite)
        return len(data)

    def _read(self, name, maximum):
        object_key(name)
        if type(maximum) is not int or not 0 <= maximum <= self.max_bytes:
            raise ValueError("Invalid plaintext budget")
        raw = bytearray()
        limit = maximum + _OVERHEAD
        with self._disk.open_read(name) as stream:
            while True:
                length = min(65536, limit - len(raw) + 1)
                chunk = stream.read(length)
                if type(chunk) is not bytes or len(chunk) > length:
                    raise ValueError("Invalid encrypted object read")
                if not chunk:
                    break
                raw.extend(chunk)
                if len(raw) > limit:
                    raise ValueError("Encrypted object exceeds budget")
        raw = bytes(raw)
        try:
            if not raw.startswith(_MAGIC) or len(raw) < len(_MAGIC) + 1:
                raise ValueError("Invalid envelope")
            key_len = raw[len(_MAGIC)]
            end = len(_MAGIC) + 1 + key_len
            if not 1 <= key_len <= 32 or len(raw) < end + 28:
                raise ValueError("Invalid envelope")
            key_id = raw[len(_MAGIC) + 1:end].decode("ascii")
            cipher = self._keys[key_id]
            data = cipher.decrypt(raw[end:end + 12], raw[end + 12:], self._aad(name, raw[:end]))
        except (KeyError, UnicodeError, InvalidTag, ValueError):
            raise ValueError("Encrypted object authentication failed") from None
        if len(data) > maximum:
            raise ValueError("Plaintext exceeds budget")
        return key_id, data

    def get(self, name):
        return self._read(name, self.max_bytes)[1]

    def get_bounded(self, name, *, max_bytes):
        return self._read(name, max_bytes)[1]

    def open_read(self, name):
        return io.BytesIO(self.get(name))

    def exists(self, name):
        return self._disk.exists(object_key(name))

    def delete(self, name):
        return self._disk.delete(object_key(name))

    def copy(self, source, destination, *, overwrite=False):
        return self.put(destination, self.get(source), overwrite=overwrite)

    def key_status(self, name):
        key_id, _ = self._read(name, self.max_bytes)
        return {"key_id": key_id, "needs_rotation": key_id != self.active_key}

    def rotate(self, name, *, lock):
        """Serialize with the same application lock used by all object writers."""
        with lock:
            key_id, data = self._read(name, self.max_bytes)
            if key_id == self.active_key:
                return False
            self.put(name, data)
            return True


    def plaintext_inventory(self,names,*,max_total=16777216):
        """Authenticate each selected object before reporting its key and size."""
        import hashlib
        from .filesystem_object_key_policy import object_key_inventory
        if type(max_total) is not int or not 1<=max_total<=16777216:
            raise ValueError("Invalid inventory budget")
        rows=object_key_inventory(names,maximum=100)
        result={}
        remaining=max_total
        for name in rows:
            key_id,data=self._read(name,min(self.max_bytes,remaining))
            remaining-=len(data)
            result[name]={"key_id":key_id,"bytes":len(data),
                          "sha256":hashlib.sha256(data).hexdigest(),
                          "needs_rotation":key_id!=self.active_key}
        return result

    def rotation_preview(self,names,*,max_total=16777216):
        """Return a content-bound plan, without publishing any changes."""
        from .storage_atomic_json_document import document_canonical_digest
        inventory=self.plaintext_inventory(names,max_total=max_total)
        plan={"active_key":self.active_key,"objects":inventory}
        return {"plan":plan,"digest":document_canonical_digest(plan)}

    def rotate_confirmed(self,names,expected,*,lock,max_total=16777216):
        """Revalidate the whole plan under the shared writer lock.

        Each object is replaced atomically; the batch is not a distributed
        transaction. On storage failure, report acknowledged replacements
        and the uncertain object instead of claiming all-or-nothing success.
        """
        import hashlib,hmac
        from .filesystem_object_key_policy import object_key_inventory
        if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):
            raise ValueError("Invalid confirmation digest")
        rows=object_key_inventory(names,maximum=100)
        with lock:
            preview=self.rotation_preview(rows,max_total=max_total)
            if not hmac.compare_digest(expected,preview["digest"]):
                raise ValueError("Rotation plan changed")
            rotated=[]
            unchanged=[]
            remaining=max_total
            for name in rows:
                entry=preview["plan"]["objects"][name]
                try:
                    key_id,data=self._read(name,min(self.max_bytes,remaining))
                    remaining-=len(data)
                    if key_id!=entry["key_id"] or hashlib.sha256(data).hexdigest()!=entry["sha256"] or len(data)!=entry["bytes"]:
                        raise ValueError("Object changed")
                    if key_id==self.active_key:
                        unchanged.append(name)
                        continue
                    self.put(name,data)
                    rotated.append(name)
                except Exception as exc:
                    return {"rotated":tuple(rotated),"unchanged":tuple(unchanged),
                            "pending":tuple(k for k in rows if k not in rotated and k not in unchanged),
                            "uncertain":name,"error_type":type(exc).__name__}
            return {"rotated":tuple(rotated),"unchanged":tuple(unchanged),
                    "pending":(),"uncertain":None,"error_type":None}

    def get_verified(self,name,expected,*,max_bytes=None,size=None):
        from .storage_verified_read_snapshot import validate_digest,require_snapshot
        validate_digest(expected)
        if size is not None and (type(size) is not int or not 0<=size<=self.max_bytes):
            raise ValueError("Invalid expected size")
        return require_snapshot(self.get_bounded(name,max_bytes=self.max_bytes if max_bytes is None else max_bytes),
                                expected,size=size)
