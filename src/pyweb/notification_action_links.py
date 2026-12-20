from urllib.parse import urlsplit
from dataclasses import dataclass

@dataclass(frozen=True)
class NotificationAction:
    label: str
    url: str
    def __post_init__(self):
        if not isinstance(self.label,str) or not self.label.strip() or len(self.label)>128 or any(ord(c)<32 or ord(c)==127 for c in self.label):
            raise ValueError("Invalid action label")
        if not isinstance(self.url,str) or len(self.url)>2048 or any(c.isspace() or ord(c)<32 or ord(c)==127 or c in '<>"\\' for c in self.url):
            raise ValueError("Invalid action URL")
        parsed=urlsplit(self.url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username is not None or parsed.password is not None:
            raise ValueError("Expected HTTPS action URL")
    def as_dict(self):
        return {"label":self.label,"url":self.url}
