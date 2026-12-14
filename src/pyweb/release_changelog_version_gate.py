import re
from pathlib import Path
def verify_changelog(path,version):
    if not isinstance(version,str) or not re.fullmatch(r"[0-9][A-Za-z0-9.+!-]{0,79}",version):raise ValueError("Invalid version")
    text=Path(path).read_text(encoding="utf-8")
    headings=list(re.finditer(r"^##\s+(?:\[([^\]\n]+)\]|([^\s]+))[^\n]*$",text,re.MULTILINE))
    matches=[i for i,h in enumerate(headings) if (h.group(1) or h.group(2))==version]
    if len(matches)!=1:raise ValueError("Unique release heading required")
    i=matches[0]
    section=text[headings[i].end():headings[i+1].start() if i+1<len(headings) else len(text)]
    if not any(line.strip().startswith(("- ","* ")) for line in section.splitlines()):raise ValueError("Release notes missing")
    return version
