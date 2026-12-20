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
