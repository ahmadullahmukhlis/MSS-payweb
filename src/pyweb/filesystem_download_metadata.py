from dataclasses import dataclass
from datetime import datetime,timezone
from email.utils import format_datetime
import re

@dataclass(frozen=True)
class DownloadMetadata:
    size:int
    modified:datetime
    digest:str
    def __post_init__(self):
        if type(self.size) is not int or self.size<0 or self.modified.utcoffset() is None or not isinstance(self.digest,str) or not re.fullmatch(r"[0-9a-f]{64}",self.digest):
            raise ValueError("Invalid download metadata")
    def headers(self):
        return {"Content-Length":str(self.size),"Last-Modified":format_datetime(self.modified.astimezone(timezone.utc),usegmt=True),"ETag":'"'+self.digest+'"'}
    def matches_etag(self,value):
        return value==self.headers()["ETag"]
