from dataclasses import dataclass
import re
@dataclass(frozen=True)
class ManifestEntry:
    key: str
    size: int
    digest: str
    def __post_init__(self):
        if not isinstance(self.key,str) or not self.key or type(self.size) is not int or self.size<0 or not isinstance(self.digest,str) or not re.fullmatch(r"[0-9a-f]{64}",self.digest):
            raise ValueError("Invalid manifest entry")
def compare_manifests(before,after):
    def index(entries):
        result={}
        for number,entry in enumerate(entries):
            if number>=100000:raise ValueError('Manifest exceeds budget')
            if not isinstance(entry,ManifestEntry) or entry.key in result: raise ValueError("Invalid or duplicate entry")
            result[entry.key]=entry
        return result
    a,b=index(before),index(after)
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}


def manifest_report(before,after):
    from itertools import islice
    a,b=tuple(islice(before,100001)),tuple(islice(after,100001))
    changes=compare_manifests(a,b)
    unchanged=tuple(sorted({row.key for row in a}&{row.key for row in b}-set(changes["changed"])))
    return {**changes,"unchanged":unchanged,"byte_delta":sum(row.size for row in b)-sum(row.size for row in a)}
