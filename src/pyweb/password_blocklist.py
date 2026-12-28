"""Bounded offline screening against application-maintained SHA-256 digests."""
import hashlib
import os
import re
import stat

class DigestPasswordBlocklist:
    __slots__=("_digests",)
    def __init__(self,digests):
        if not isinstance(digests,(tuple,list,set,frozenset)) or not 1<=len(digests)<=100000:
            raise ValueError("Invalid password blocklist inventory")
        if any(not isinstance(item,str) or not re.fullmatch(r"[0-9a-fA-F]{64}",item) for item in digests):
            raise ValueError("Invalid password blocklist digest")
        self._digests=frozenset(bytes.fromhex(item) for item in digests)

    @classmethod
    def from_file(cls,path,*,max_entries=100000):
        if type(max_entries) is not int or not 1<=max_entries<=100000:
            raise ValueError("Invalid password blocklist budget")
        limit=66*max_entries
        fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK)
        try:
            info=os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size>limit:
                raise ValueError("Invalid password blocklist file")
            with os.fdopen(fd,"rb",closefd=False) as stream:
                raw=stream.read(limit+1)
        finally:
            os.close(fd)
        if len(raw)>limit:raise ValueError("Password blocklist exceeds budget")
        try:lines=raw.decode("ascii").splitlines()
        except UnicodeError:raise ValueError("Invalid password blocklist encoding") from None
        if not 1<=len(lines)<=max_entries:raise ValueError("Invalid password blocklist size")
        return cls(lines)

    def __call__(self,password):
        if not isinstance(password,str) or len(password)>4096:raise ValueError("Invalid password")
        try:raw=password.encode("utf-8")
        except UnicodeError:raise ValueError("Invalid password encoding") from None
        if len(raw)>4096:raise ValueError("Invalid password length")
        return hashlib.sha256(raw).digest() in self._digests

    def count(self):
        return len(self._digests)
