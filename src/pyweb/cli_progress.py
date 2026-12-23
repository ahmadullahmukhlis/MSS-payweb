"""Bounded, synchronous progress reporting for application console commands."""
import sys
from contextlib import contextmanager
from .cli_tables import clean_cell
from .cli_presentation import color_enabled, paint

class Progress:
    def __init__(self,total,*,label="Progress",stream=None,width=24):
        if type(total) is not int or total<0:
            raise ValueError("Total must be a nonnegative integer")
        if type(width) is not int or not 5<=width<=80:
            raise ValueError("Width must be between 5 and 80")
        self.total=total
        self.label=clean_cell(label)
        self.stream=sys.stderr if stream is None else stream
        self.width=width
        self.current=0
        self.active=False
        self.terminal=bool(getattr(self.stream,"isatty",lambda:False)())
        self.last_length=0

    def _render(self,final=None):
        fraction=self.current/self.total if self.total else 1
        filled=int(fraction*self.width)
        line=f"{self.label} [{'#'*filled}{'-'*(self.width-filled)}] {self.current}/{self.total} {int(fraction*100)}%"
        if final:line+=" · "+final
        if self.terminal:
            self.stream.write("\r"+line.ljust(self.last_length)+("\n" if final else ""))
            self.last_length=len(line)
        elif final or self.current==0:
            self.stream.write(line+"\n")
        self.stream.flush()

    def __enter__(self):
        if self.active:raise RuntimeError("Progress already active")
        self.current=0
        self.last_length=0
        self.active=True
        self._render()
        return self

    def advance(self,amount=1):
        if not self.active:raise RuntimeError("Progress is not active")
        if type(amount) is not int or amount<0 or self.current+amount>self.total:
            raise ValueError("Progress exceeds bounds")
        self.current+=amount
        if self.terminal:self._render()
        return self.current

    def __exit__(self,kind,value,traceback):
        self.active=False
        self._render("Failed" if kind is not None else "Completed" if self.current==self.total else "Incomplete")
        return False

@contextmanager
def status(label,*,stream=None,color_mode=None):
    stream=sys.stderr if stream is None else stream
    label=clean_cell(label)
    color=color_enabled(stream,color_mode)
    print(label+" ...",file=stream,flush=True)
    try:
        yield
    except BaseException:
        print(paint("FAILED","31",color)+"  "+label,file=stream,flush=True)
        raise
    else:
        print(paint("DONE","32",color)+"  "+label,file=stream,flush=True)

def progress_remaining(progress):
    return progress.total - progress.current

def progress_fraction(progress):
    return progress.current / progress.total if progress.total else 1.0

def progress_report(progress):
    return {"total": progress.total, "completed": progress.current, "remaining": progress_remaining(progress), "fraction": progress_fraction(progress)}

def progress_advance_to(progress, completed):
    if type(completed) is not int or not progress.current <= completed <= progress.total:
        raise ValueError("invalid completed count")
    progress.advance(completed - progress.current)
    return progress_report(progress)

def progress_assert_complete(progress):
    if progress_remaining(progress):
        raise ValueError("progress incomplete")
    return progress_report(progress)

def progress_iter(items, total, **options):
    with Progress(total, **options) as progress:
        for item in items:
            if not progress_remaining(progress):
                raise ValueError("too many items")
            yield item
            progress.advance()
        progress_assert_complete(progress)

def progress_map(function, items, total, **options):
    return [function(item) for item in progress_iter(items, total, **options)]

def progress_each(function, items, total, **options):
    count = 0
    for item in progress_iter(items, total, **options):
        function(item)
        count += 1
    return count

def progress_chunks(items, total, size, **options):
    if type(size) is not int or size < 1:
        raise ValueError("invalid chunk size")
    chunk = []
    for item in progress_iter(items, total, **options):
        chunk.append(item)
        if len(chunk) == size:
            yield tuple(chunk)
            chunk.clear()
    if chunk:
        yield tuple(chunk)

def progress_run(operations, **options):
    operations = tuple(operations)
    return progress_map(lambda operation: operation(), operations, len(operations), **options)
