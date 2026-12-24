"""Private file fields. Staged files are explicitly owned and signed.
Application storage must be private; configure lifecycle cleanup for unused uploads.
"""
import hashlib
import hmac
import json
import re
import secrets
from dataclasses import dataclass
from pathlib import PurePath
from io import BytesIO
from fastapi import HTTPException
from sqlalchemy import JSON, inspect
from .resource_collections import invalid

_SAFE_TYPES = {"application/pdf": ".pdf", "text/plain": ".txt", "image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}


@dataclass(frozen=True)
class FileField:
    storage: object
    secret: bytes
    owner: object
    types: tuple = ("application/pdf", "text/plain")
    max_bytes: int = 5 * 1024 * 1024
    max_files: int = 5
    profile: bool = False

    def check(self, model, key):
        if not isinstance(inspect(model).column_attrs[key].columns[0].type, JSON):
            raise ValueError("File field requires a JSON column")
        if not isinstance(self.secret, bytes) or len(self.secret) < 32 or not callable(self.owner):
            raise ValueError("File fields require an application secret and stable owner callback")
        if not all(callable(getattr(self.storage, m, None)) for m in ("put", "get_bounded", "delete")):
            raise ValueError("Private bounded storage required")
        if not self.types or not set(self.types) <= set(_SAFE_TYPES) or not 1 <= self.max_files <= 20 or not 1 <= self.max_bytes <= 20 * 1024 * 1024:
            raise ValueError("Invalid file field policy")
        if self.profile and (self.max_files != 1 or not all(t.startswith("image/") for t in self.types)):
            raise ValueError("Profile image requires one image")

    def metadata(self):
        return {"type": "profile-image" if self.profile else "file-upload", "multiple": self.max_files > 1, "accept": ",".join(self.types), "maxBytes": self.max_bytes, "maxFiles": self.max_files, "privateUpload": True}

    def _owner(self, user):
        value = self.owner(user)
        if not isinstance(value, (str, int)) or isinstance(value, bool) or not str(value):
            raise ValueError("Invalid stable upload owner")
        return hmac.new(self.secret, str(value).encode(), hashlib.sha256).hexdigest()

    def _sign(self, data, user, namespace):
        payload = json.dumps([self._owner(user), namespace, data], sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
        return hmac.new(self.secret, payload, hashlib.sha256).hexdigest()

    def stage(self, data, name, media_type, user, namespace):
        if not isinstance(data, bytes) or not data or len(data) > self.max_bytes or media_type not in self.types:
            raise HTTPException(422, "Invalid file type or size")
        name = PurePath(str(name).replace("\\", "/")).name
        if not name or len(name) > 200 or any(ord(c) < 32 or ord(c) == 127 for c in name):
            raise HTTPException(422, "Invalid filename")
        if media_type == "application/pdf" and not data.startswith(b"%PDF-"):
            raise HTTPException(422, "Invalid PDF")
        if media_type == "text/plain":
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                raise HTTPException(422, "Invalid UTF-8 text") from None
            if b"\x00" in data:
                raise HTTPException(422, "Invalid text file")
        if media_type.startswith("image/"):
            try:
                from PIL import Image
            except ImportError:
                raise HTTPException(503, "Install the pyweb images extra") from None
            try:
                with Image.open(BytesIO(data)) as img:
                    expected = {"image/png":"PNG","image/jpeg":"JPEG","image/webp":"WEBP"}[media_type]
                    if img.format != expected or img.width * img.height > 16000000:
                        raise ValueError()
                    img.load()
                    img = img.convert("RGB")
                    if self.profile:
                        img.thumbnail((1024, 1024))
                    out = BytesIO()
                    img.save(out, format=expected)
                    data = out.getvalue()
            except (OSError, ValueError, Image.DecompressionBombError):
                raise HTTPException(422, "Invalid image") from None
            if len(data) > self.max_bytes:
                raise HTTPException(422, "Processed image exceeds limit")
        key = "resource-files/" + secrets.token_hex(24) + _SAFE_TYPES[media_type]
        ref = {"key":key,"name":name,"type":media_type,"size":len(data)}
        self.storage.put(key, data)
        return {**ref, "signature":self._sign(ref,user,namespace)}

    def validate(self, key, value, user, namespace, *, existing=()):
        if not isinstance(value, list) or len(value)>self.max_files:
            invalid(key, "Invalid file count")
        checked=[]
        for item in value:
            if not isinstance(item,dict) or set(item)!={"key","name","type","size","signature"}:
                invalid(key,"Invalid file reference")
            data={k:v for k,v in item.items() if k!="signature"}
            if not isinstance(data["key"],str) or not re.fullmatch(r"resource-files/[0-9a-f]{48}\.(pdf|txt|png|jpg|webp)",data["key"]) or data["type"] not in self.types or type(data["size"]) is not int or not 0<data["size"]<=self.max_bytes or not isinstance(data["name"],str) or not 1<=len(data["name"])<=200 or not isinstance(item["signature"],str) or not re.fullmatch(r"[0-9a-f]{64}",item["signature"]):
                invalid(key,"Invalid file reference")
            if item not in existing and not hmac.compare_digest(self._sign(data,user,namespace),item["signature"]):
                invalid(key,"File reference is unavailable")
            if data["key"] in {r["key"] for r in checked}:
                invalid(key,"Duplicate file")
            checked.append(dict(item))
        return checked
