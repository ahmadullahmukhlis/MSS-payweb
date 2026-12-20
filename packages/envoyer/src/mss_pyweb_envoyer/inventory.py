"""Read-only release inventory for trusted POSIX deployment directories."""
from pyweb.envoyer import Releases
from itertools import islice

def release_inventory(releases,*,maximum=1000):
    if not isinstance(releases,Releases):raise TypeError("Releases instance required")
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid inventory limit")
    with releases._lock():
        active=releases.active()
        entries=list(islice(releases.releases.iterdir(),maximum+1))
        if len(entries)>maximum:raise ValueError("Release inventory exceeded")
        rows=[]
        for path in sorted(entries,key=lambda p:p.name):
            if path.is_symlink() or not path.is_dir():continue
            try:releases.target(path.name)
            except ValueError:continue
            rows.append({"name":path.name,"active":path.name==active})
        return {"active":active,"releases":rows}
