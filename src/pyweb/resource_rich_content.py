"""Attribute-free rich HTML subset shared with the browser editor."""
from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
from fastapi import HTTPException
from sqlalchemy import inspect

_ALLOWED = frozenset("p div br b strong i em u ul ol li blockquote h2 h3".split())
_DROP = frozenset("script style iframe object svg math template noscript".split())


class _Cleaner(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.stack = []
        self.drop = []

    def handle_starttag(self, tag, attrs):
        if self.drop:
            if tag in _DROP:
                self.drop.append(tag)
            return
        if tag in _DROP:
            self.drop.append(tag)
        elif tag in _ALLOWED:
            self.parts.append("<" + tag + ">")
            if tag != "br":
                self.stack.append(tag)

    def handle_endtag(self, tag):
        if self.drop:
            if tag == self.drop[-1]:
                self.drop.pop()
            return
        if tag in self.stack:
            while self.stack:
                current = self.stack.pop()
                self.parts.append("</" + current + ">")
                if current == tag:
                    break

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data):
        if not self.drop:
            self.parts.append(escape(data, quote=False))

    def result(self):
        return "".join(self.parts) + "".join("</" + t + ">" for t in reversed(self.stack))


def sanitize_rich_text(value, *, max_length=100000):
    if type(max_length) is not int or not 1 <= max_length <= 1000000:
        raise ValueError("Invalid rich text budget")
    if not isinstance(value, str) or len(value) > max_length:
        raise ValueError("Invalid rich text length")
    parser = _Cleaner()
    parser.feed(value)
    parser.close()
    result = parser.result()
    if len(result) > max_length:
        raise ValueError("Rich text exceeds maximum length")
    return result


@dataclass(frozen=True)
class RichTextField:
    max_length: int = 100000

    def check(self, model, key):
        if inspect(model).column_attrs[key].columns[0].type.python_type is not str:
            raise ValueError("Rich text requires a text column")
        sanitize_rich_text("", max_length=self.max_length)

    def validate(self, key, value, session, user, request):
        if value is None:
            return None
        try:
            return sanitize_rich_text(value, max_length=self.max_length)
        except ValueError:
            raise HTTPException(422, detail=[{"loc":["body",key],"msg":"Invalid rich text or length","type":"value_error"}]) from None

    def metadata(self):
        return {"type":"rich-editor","maxLength":self.max_length}
