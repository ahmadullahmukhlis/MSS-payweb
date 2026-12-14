"""Line-oriented searchable selection and progress helpers for trusted CLI tools."""
from collections.abc import Mapping
from .prompts import Prompts, _label

class SearchPrompts(Prompts):
    def search(self, label, options, *, query_default=""):
        _label(label)
        if not isinstance(options, Mapping) or not 1 <= len(options) <= 100:
            raise ValueError("Expected bounded named choices")
        # Validate all labels/keys without printing the entire list.
        for key, title in options.items():
            import re
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", key):
                raise ValueError("Invalid option key")
            _label(title)
        query = self.text(label + " search", default=query_default, required=False).casefold()
        matches = {key: title for key, title in options.items() if query in title.casefold() or query in key.casefold()}
        if not matches:
            raise ValueError("No matching options")
        if len(matches) == 1:
            return next(iter(matches))
        return self.select(label, matches)

    def progress(self, label, items, action, *, total):
        _label(label)
        if type(total) is not int or not 0 <= total <= 10000 or not callable(action):
            raise ValueError("Invalid progress operation")
        completed = 0
        for item in items:
            if completed >= total:
                raise ValueError("Progress item count exceeds declared total")
            action(item)
            completed += 1
            self._write(f"{label}: {completed}/{total}\n")
        if completed != total:
            raise ValueError("Progress item count differs from declared total")
        return completed
