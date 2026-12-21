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

def read_changelog(path,*,maximum=1048576):
    if type(maximum) is not int or not 1<=maximum<=16777216: raise ValueError('Invalid byte budget')
    with Path(path).open('rb') as stream: raw=stream.read(maximum+1)
    if len(raw)>maximum: raise ValueError('Changelog budget exceeded')
    return raw.decode('utf-8')

def release_sections(text):
    if not isinstance(text,str) or len(text)>16777216: raise ValueError('Invalid changelog')
    headings=list(re.finditer(r'^##\s+(?:\[([^\]\n]+)\]|([^\s]+))[^\n]*$',text,re.MULTILINE))
    result={}
    for i,h in enumerate(headings):
        key=h.group(1) or h.group(2)
        if key in result: raise ValueError('Duplicate release heading')
        result[key]=text[h.end():headings[i+1].start() if i+1<len(headings) else len(text)].strip()
    return result

def release_versions(text):
    return tuple(release_sections(text))

def release_notes(text,version):
    return release_sections(text)[version]

def release_bullets(text,version):
    return tuple(line.strip()[2:].strip() for line in release_notes(text,version).splitlines() if line.strip().startswith(('- ','* ')) and line.strip()[2:].strip())

def release_note_count(text,version):
    return len(release_bullets(text,version))

def release_heading_latest(text):
    return next(iter(release_sections(text)),None)

def release_require_notes(text,version,*,minimum=1):
    if type(minimum) is not int or not 1<=minimum<=1000: raise ValueError('Invalid note minimum')
    rows=release_bullets(text,version)
    if len(rows)<minimum: raise ValueError('Insufficient release notes')
    return rows

def release_changes(previous,current):
    a,b=map(release_sections,(previous,current))
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':tuple(k for k in b if k in a and a[k]!=b[k])}

def release_gate_report(path,version,*,minimum=1,maximum=1048576):
    text=read_changelog(path,maximum=maximum)
    notes=release_require_notes(text,version,minimum=minimum)
    return {'version':version,'notes':len(notes),'first_heading':release_heading_latest(text)}
