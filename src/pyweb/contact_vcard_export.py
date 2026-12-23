"""Generate bounded vCard 4.0 contact downloads."""
from dataclasses import dataclass
import re


def escape(value):
    if not isinstance(value, str) or len(value) > 4096 or any(ord(c) < 32 and c not in "\r\n" or ord(c) == 127 for c in value):
        raise ValueError("Invalid contact text")
    return value.replace("\\", "\\\\").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;")


def fold(value):
    parts, line, size = [], "", 0
    for char in value:
        n = len(char.encode("utf-8"))
        if size + n > 75:
            parts.append(line)
            line, size = " ", 1
        line += char
        size += n
    return "\r\n".join([*parts, line])


@dataclass(frozen=True)
class Contact:
    name: str
    uid: str
    family: str = ""
    given: str = ""
    organization: str = ""
    title: str = ""
    emails: tuple[str, ...] = ()
    phones: tuple[str, ...] = ()
    note: str = ""

    def lines(self):
        if not self.name or not self.uid:
            raise ValueError("Name and UID required")
        rows = ["BEGIN:VCARD", "VERSION:4.0", "FN:" + escape(self.name),
                "UID;VALUE=text:" + escape(self.uid),
                "N:" + escape(self.family) + ";" + escape(self.given) + ";;;"]
        for key, value in (("ORG", self.organization), ("TITLE", self.title), ("NOTE", self.note)):
            if value:
                rows.append(key + ":" + escape(value))
        for values, key, pattern in ((self.emails, "EMAIL:", r"[^\s@,;]+@[^\s@,;]+"),
                                     (self.phones, "TEL;VALUE=text:", r"\+?[0-9][0-9 ()-]{0,30}")):
            if not isinstance(values, tuple) or len(values) > 20:
                raise ValueError("Invalid contact field collection")
            for value in dict.fromkeys(values):
                if not isinstance(value, str) or len(value) > 254 or not re.fullmatch(pattern, value):
                    raise ValueError("Invalid contact address")
                rows.append(key + escape(value))
        return [*rows, "END:VCARD"]


def export_contacts(contacts, *, max_contacts=500, max_bytes=1_000_000):
    if type(max_contacts) is not int or max_contacts < 0 or type(max_bytes) is not int or max_bytes <= 0:
        raise ValueError("Invalid export limits")
    output = bytearray()
    seen = set()
    for index, contact in enumerate(contacts):
        if index >= max_contacts:
            raise ValueError("Contact limit exceeded")
        if not isinstance(contact, Contact):
            raise TypeError("Expected Contact")
        lines = contact.lines()
        if contact.uid in seen:
            raise ValueError("Duplicate contact UID")
        seen.add(contact.uid)
        data = ("\r\n".join(map(fold, lines)) + "\r\n").encode("utf-8")
        if len(output) + len(data) > max_bytes:
            raise ValueError("Contact byte limit exceeded")
        output.extend(data)
    return bytes(output)


def contact_response(contacts, **limits):
    from starlette.responses import Response
    return Response(export_contacts(contacts, **limits), media_type="text/vcard",
                    headers={"Cache-Control": "private, no-store", "Content-Disposition": 'attachment; filename="contacts.vcf"'})
