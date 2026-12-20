"""Context-managed terminal spinner with plain-text fallback."""
import math
import sys
from threading import Event, Thread
from .cli_presentation import color_enabled, paint
from .cli_tables import clean_cell

class Spinner:
    frames=("|","/","-","\\")
    def __init__(self,label,*,stream=None,interval=0.12,color_mode=None):
        if type(interval) not in (int,float) or not math.isfinite(interval) or not 0.05<=interval<=2:
            raise ValueError("Spinner interval must be between 0.05 and 2 seconds")
        self.label=clean_cell(label)
        self.stream=sys.stderr if stream is None else stream
        self.interval=interval
        self.animate=color_enabled(self.stream,color_mode) and bool(getattr(self.stream,"isatty",lambda:False)())
        self.color=color_enabled(self.stream,color_mode)
        self.stop=Event()
        self.thread=None
        self.active=False

    def _write(self,value):
        self.stream.write(value)
        self.stream.flush()

    def _loop(self):
        index=1
        while not self.stop.wait(self.interval):
            try:
                self._write("\r"+paint(self.frames[index%len(self.frames)],"36",self.color)+"  "+self.label)
            except (OSError,ValueError):
                return
            index+=1

    def __enter__(self):
        if self.active:raise RuntimeError("Spinner already active")
        self.stop.clear()
        if self.animate:
            self._write(paint(self.frames[0],"36",self.color)+"  "+self.label)
            self.thread=Thread(target=self._loop,name="pyweb-console-spinner",daemon=True)
            self.thread.start()
        else:
            self._write(self.label+" ...\n")
        self.active=True
        return self

    def __exit__(self,kind,value,traceback):
        self.stop.set()
        if self.thread is not None:
            self.thread.join()
            self.thread=None
        self.active=False
        label="FAILED" if kind is not None else "DONE"
        line=paint(label,"31" if kind is not None else "32",self.color)+"  "+self.label
        try:
            self._write(("\r" if self.animate else "")+line+"\n")
        except (OSError,ValueError):
            if kind is None:raise
        return False
