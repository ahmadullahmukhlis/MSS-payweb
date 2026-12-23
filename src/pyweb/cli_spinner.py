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

def spinner_label(value):
    label=clean_cell(value)
    if not label.strip() or len(label)>256:raise ValueError('Invalid task label')
    return label

def spinner_tasks(tasks):
    from collections.abc import Mapping
    if not isinstance(tasks,Mapping) or not 1<=len(tasks)<=100 or any(not isinstance(k,str) or not callable(v) for k,v in tasks.items()):raise ValueError('Invalid task registry')
    labels=[spinner_label(k) for k in tasks]
    if len(set(labels))!=len(labels):raise ValueError('Duplicate task label')
    return tuple(zip(labels,tasks.values()))

def run_spinner(label,callback,*,stream=None,interval=.12,color_mode=None):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Expected callback')
    with Spinner(spinner_label(label),stream=stream,interval=interval,color_mode=color_mode):return sync_call(callback)

async def run_spinner_async(label,callback,*,stream=None,interval=.12,color_mode=None):
    from inspect import isawaitable
    if not callable(callback):raise TypeError('Expected callback')
    with Spinner(spinner_label(label),stream=stream,interval=interval,color_mode=color_mode):
        value=callback()
        return await value if isawaitable(value) else value

def spinner_sequence(tasks,**options):
    return {label:run_spinner(label,callback,**options) for label,callback in spinner_tasks(tasks)}

def spinner_settled(tasks,**options):
    results={};errors={}
    for label,callback in spinner_tasks(tasks):
        try:results[label]=run_spinner(label,callback,**options)
        except Exception as exc:errors[label]=type(exc).__name__
    return {'results':results,'errors':errors}

def spinner_report(report):
    if not isinstance(report,dict) or set(report)!={'results','errors'} or any(not isinstance(v,dict) for v in report.values()) or report['results'].keys()&report['errors'].keys():raise ValueError('Invalid report')
    return {'passed':len(report['results']),'failed':len(report['errors']),'success':not report['errors']}

def spinner_require_success(report):
    if not spinner_report(report)['success']:raise RuntimeError('Console tasks failed')
    return dict(report['results'])

def spinner_selected(tasks,names,**options):
    rows=dict(spinner_tasks(tasks))
    if not isinstance(names,(tuple,list)) or not names or len(set(names))!=len(names) or not set(names)<=rows.keys():raise ValueError('Invalid selection')
    return spinner_sequence({name:rows[name] for name in names},**options)

def spinner_timed(label,callback,**options):
    from time import monotonic
    start=monotonic();result=run_spinner(label,callback,**options)
    return {'result':result,'seconds':max(0,monotonic()-start)}
