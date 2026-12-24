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


    def paged_search(self,label,options,*,page_size=10,default=None):
        """Accessible line-based search over bounded local choices.

        Empty query lists all choices. Navigation commands are n/p, s to
        search again, and q to cancel. Noninteractive mode requires a key.
        """
        import re
        import unicodedata
        from .prompts import PromptCancelled,PromptUnavailable
        _label(label)
        if not isinstance(options,Mapping) or not 1<=len(options)<=1000:
            raise ValueError("Expected bounded named choices")
        if type(page_size) is not int or not 1<=page_size<=50:
            raise ValueError("Invalid page size")
        choices=dict(options)
        for key,title in choices.items():
            if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",key):
                raise ValueError("Invalid option key")
            _label(title)
        if default is not None and (not isinstance(default,str) or default not in choices):
            raise ValueError("Invalid default choice")
        if not self.interactive:
            if default is None:raise PromptUnavailable("Explicit selection required")
            return default
        def normalize(value):
            return unicodedata.normalize("NFKC",value).casefold()
        def find():
            query=normalize(self.text(label+" search",required=False,default=""))
            return [(key,title) for key,title in choices.items()
                    if query in normalize(key) or query in normalize(title)]
        matches=find()
        page=0
        invalid=0
        # Separate command budget prevents infinite navigation.
        for _ in range(1000):
            pages=max(1,(len(matches)+page_size-1)//page_size)
            visible=matches[page*page_size:(page+1)*page_size]
            self._write(f"Page {page+1}/{pages} ({len(matches)} matches)\n")
            for number,(_,title) in enumerate(visible,1):
                self._write(f"{number}. {title}\n")
            raw=self._read("Choose number, n next, p previous, s search, q cancel: ").strip().lower()
            if raw=="q":raise PromptCancelled("Prompt cancelled")
            if raw=="" and default is not None:return default
            if raw=="s":
                matches=find();page=0;invalid=0;continue
            if raw=="n" and page+1<pages:
                page+=1;invalid=0;continue
            if raw=="p" and page>0:
                page-=1;invalid=0;continue
            if re.fullmatch(r"[0-9]{1,2}",raw) and 1<=int(raw)<=len(visible):
                return visible[int(raw)-1][0]
            invalid+=1
            self._write("Invalid selection. Try again.\n")
            if invalid>=self.attempts:raise PromptCancelled("Too many invalid attempts")
        raise PromptCancelled("Navigation limit exceeded")
