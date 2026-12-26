"""Issue authenticated, version-bound local storage download links."""
from hashlib import sha256
from hmac import compare_digest
from fastapi import Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from starlette.responses import Response

from .signed_urls import SignedURLs, _path
from .filesystem_object_key_policy import object_key
from .storage_verified_read_snapshot import read_snapshot, read_verified, snapshot_manifest
from .storage_private_download_response import download_filename, private_headers
from .orm_tools import sync_call

_PRIVATE = {"Cache-Control": "private, no-store"}


def _subject(subject):
    if (not isinstance(subject,str) or not 1 <= len(subject) <= 256
            or any(ord(c) < 33 or ord(c) == 127 for c in subject)):
        raise ValueError("Invalid download subject")
    return sha256(subject.encode("utf-8")).hexdigest()


class TemporaryDownloads:
    """Uses a dedicated URL signing scope and an app-owned disk.

    The caller must obtain subject from trusted authentication state, not
    query parameters. URLs are reusable until expiry, not single-use tokens.
    Object names are visible in the URL.
    """
    def __init__(self, storage, signer, *, path="/downloads/temporary", max_bytes=1048576):
        if not isinstance(signer,SignedURLs) or not callable(getattr(storage,"open_read",None)):
            raise TypeError("Expected disk and signed URL service")
        if type(max_bytes) is not int or not 0 <= max_bytes <= 16777216:
            raise ValueError("Invalid snapshot budget")
        self.storage,self.signer,self.path,self.max_bytes = storage,signer,_path(path),max_bytes

    @staticmethod
    def _authorize(actor, name, authorize):
        if actor is None or not callable(authorize) or sync_call(authorize,actor,name) is not True:
            raise PermissionError("Download denied")

    def issue(self, name, *, actor, subject, authorize, filename=None, ttl=300):
        if type(ttl) is not int or not 1<=ttl<=self.signer.max_ttl:raise ValueError("Invalid download lifetime")
        name = object_key(name)
        identity = _subject(subject)
        self._authorize(actor,name,authorize)
        filename = download_filename(name,filename)
        raw = read_snapshot(self.storage,name,max_bytes=self.max_bytes)
        manifest = snapshot_manifest(raw)
        return self.signer.temporary(self.path,{
            "object": name, "subject": identity, "sha256": manifest["sha256"],
            "size": str(manifest["bytes"]), "filename": filename,
        },ttl=ttl)

    def issue_many(self,entries,*,actor,subject,authorize,ttl=300,max_total=16777216):
        """Preflight all object policies, then issue a bounded group of links."""
        if type(ttl) is not int or not 1<=ttl<=self.signer.max_ttl or type(max_total) is not int or not 0<=max_total<=16777216:
            raise ValueError("Invalid download batch budget")
        if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=50:
            raise ValueError("Invalid download batch")
        identity=_subject(subject);rows=[];seen=set()
        for entry in entries:
            if not isinstance(entry,(tuple,list)) or len(entry)!=2:raise ValueError("Invalid download entry")
            name=object_key(entry[0])
            if name in seen:raise ValueError("Duplicate object")
            seen.add(name);rows.append((name,download_filename(name,entry[1])))
        for name,_ in rows:self._authorize(actor,name,authorize)
        output=[];total=0
        for name,filename in rows:
            raw=read_snapshot(self.storage,name,max_bytes=min(self.max_bytes,max_total-total))
            manifest=snapshot_manifest(raw);total+=manifest["bytes"]
            url=self.signer.temporary(self.path,{"object":name,"subject":identity,"sha256":manifest["sha256"],
                "size":str(manifest["bytes"]),"filename":filename},ttl=ttl)
            output.append({"object":name,"url":url,"bytes":manifest["bytes"]})
        return output

    def redeem(self, path, query, *, actor, subject, authorize, method="GET"):
        if path != self.path or method != "GET":
            raise PermissionError("Download denied")
        fields = self.signer.verify(path,query,method=method)
        if set(fields) != {"object","subject","sha256","size","filename"}:
            raise ValueError("Invalid download parameters")
        if not compare_digest(fields["subject"],_subject(subject)):
            raise PermissionError("Download denied")
        name = object_key(fields["object"])
        self._authorize(actor,name,authorize)
        filename = download_filename(name,fields["filename"])
        if not fields["size"].isascii() or not fields["size"].isdigit() or len(fields["size"]) > 8:
            raise ValueError("Invalid file size")
        size = int(fields["size"])
        if size > self.max_bytes:
            raise ValueError("File exceeds budget")
        raw = read_verified(self.storage,name,fields["sha256"],size=size,max_bytes=self.max_bytes)
        headers=private_headers(filename,size=len(raw))
        headers["Referrer-Policy"]="no-referrer"
        return Response(raw,media_type="application/octet-stream",headers=headers)

    def dependency(self, current_user, subject_for, authorize):
        if not all(callable(v) for v in (current_user,subject_for,authorize)):
            raise TypeError("Expected authentication and access policy")

        async def endpoint(request:Request, actor=Depends(current_user)):
            if actor is None:
                raise HTTPException(404,"Not found",headers=_PRIVATE)
            try:
                raw=request.scope.get("raw_path")
                if not isinstance(raw,bytes) or raw.decode("ascii")!=self.path or request.scope.get("path")!=self.path:
                    raise ValueError("Invalid download path")
                subject = await run_in_threadpool(sync_call,subject_for,actor)
                return await run_in_threadpool(
                    self.redeem,self.path,request.scope["query_string"].decode("ascii"),
                    actor=actor,subject=subject,authorize=authorize,method=request.method)
            except (ValueError, PermissionError, FileNotFoundError, UnicodeError):
                raise HTTPException(404,"Not found",headers=_PRIVATE) from None
        return endpoint
