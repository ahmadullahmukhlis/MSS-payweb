"""POSIX local worker pool with bounded, backlog-driven process scaling."""
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time

from sqlalchemy import select, func, or_, and_
from .queue import Job
from .queue_supervision import SupervisedWorker


@dataclass(frozen=True)
class PoolConfig:
    minimum: int = 1
    maximum: int = 4
    jobs_per_worker: int = 4
    interval: int = 5
    down_samples: int = 3
    grace: int = 60

    def __post_init__(self):
        if any(type(v) is not int for v in vars(self).values()) or not (
            1 <= self.minimum <= self.maximum <= 32 and 1 <= self.jobs_per_worker <= 10000
            and 1 <= self.interval <= 60 and 1 <= self.down_samples <= 60 and 1 <= self.grace <= 3600
        ):
            raise ValueError('Invalid worker pool configuration')

    def target(self, demand):
        if type(demand) is not int or demand < 0:
            raise ValueError('Invalid queue demand')
        return min(self.maximum, max(self.minimum, (demand+self.jobs_per_worker-1)//self.jobs_per_worker))


    def capacity(self,workers):
        if type(workers) is not int or not self.minimum<=workers<=self.maximum: raise ValueError('Invalid worker count')
        return workers*self.jobs_per_worker

    def minimum_capacity(self):
        return self.capacity(self.minimum)

    def maximum_capacity(self):
        return self.capacity(self.maximum)

    def uncovered_demand(self,demand):
        self.target(demand)
        return max(0,demand-self.maximum_capacity())

    def scale_delta(self,demand,current):
        if type(current) is not int or not 0<=current<=32: raise ValueError('Invalid worker count')
        return self.target(demand)-current

    def scale_action(self,demand,current):
        delta=self.scale_delta(demand,current)
        return 'up' if delta>0 else 'down' if delta<0 else 'hold'

    def downscale_delay(self):
        return self.interval*self.down_samples

    def with_limits(self,minimum,maximum):
        from dataclasses import replace
        return replace(self,minimum=minimum,maximum=maximum)

    def with_capacity(self,jobs_per_worker):
        from dataclasses import replace
        return replace(self,jobs_per_worker=jobs_per_worker)

    def plan(self,demand,current):
        target=self.target(demand)
        return {'target':target,'delta':self.scale_delta(demand,current),'action':self.scale_action(demand,current),'capacity':self.capacity(target),'uncovered':self.uncovered_demand(demand)}

def backlog(db):
    now = int(time.time())
    with db.transaction() as s:
        return int(s.scalar(select(func.count()).select_from(Job).where(or_(
            and_(Job.state=='pending', Job.available<=now), Job.state=='running'))))


@contextmanager
def project_lock(root):
    if os.name != 'posix':
        raise ValueError('Queue pool requires a POSIX host')
    import fcntl
    path = Path(root)/'storage'/'framework'/'queue-pool.lock'
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('A queue supervisor already holds this project lock') from None
        yield
    finally:
        os.close(fd)


@contextmanager
def stop_signals(stop):
    previous = {}
    try:
        for sig in (signal.SIGINT, signal.SIGTERM):
            previous[sig] = signal.signal(sig, lambda *_: stop.set())
        yield
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


class Pool:
    def __init__(self, db, root, config=None):
        self.db, self.root = db, Path(root).resolve()
        self.config = PoolConfig() if config is None else config
        if db.engine.url.get_backend_name() == 'sqlite' and (
            db.engine.url.database in (None, '', ':memory:') or db.engine.url.query.get('mode')=='memory'
            or str(db.engine.url.database).startswith('file::memory:')):
            raise ValueError('Worker processes require a shared persistent database')
        self.children = {}  # process -> draining
        self.exits = deque()
        self.low_samples = 0
        self.closed = False

    def _start(self):
        process = subprocess.Popen([sys.executable, '-m', 'pyweb.queue_pool'], cwd=self.root,
            stdin=subprocess.PIPE, start_new_session=True, close_fds=True)
        self.children[process] = False

    def _drain(self, process):
        self.children[process] = True
        if process.stdin is not None:
            process.stdin.close()  # EOF asks child to finish its current job and exit.

    def reap(self):
        now = time.monotonic()
        while self.exits and now-self.exits[0]>=60:
            self.exits.popleft()
        for process, draining in list(self.children.items()):
            code = process.poll()
            if code is None:
                continue
            if process.stdin is not None:
                process.stdin.close()
            del self.children[process]
            if not draining or code != 0:
                self.exits.append(now)
        if len(self.exits)>=5:
            raise RuntimeError('Worker pool stopped after repeated unexpected exits')

    def tick(self):
        if self.closed:
            raise RuntimeError('Worker pool is closed')
        self.reap()
        demand = backlog(self.db)
        target = self.config.target(demand)
        active = [p for p,draining in self.children.items() if not draining]
        if len(active)<target:
            self.low_samples=0
            # At most one start per sample, including replacements; draining children count toward cap.
            if len(self.children)<self.config.maximum:
                self._start()
        elif len(active)>target:
            self.low_samples+=1
            if self.low_samples>=self.config.down_samples:
                self._drain(active[-1]);self.low_samples=0
        else:
            self.low_samples=0
        return {'demand':demand,'target':target,'active':sum(not d for d in self.children.values()),
                'draining':sum(self.children.values())}

    def shutdown(self):
        self.closed=True
        for process, draining in list(self.children.items()):
            if not draining:self._drain(process)
        deadline=time.monotonic()+self.config.grace
        for process in self.children:
            try:process.wait(timeout=max(0,deadline-time.monotonic()))
            except subprocess.TimeoutExpired:pass
        for process in self.children:
            if process.poll() is None:process.kill()
        for process in self.children:process.wait()
        self.children.clear()

    def run(self):
        stop=threading.Event()
        with project_lock(self.root), stop_signals(stop):
            try:
                while not stop.is_set():
                    self.tick()
                    stop.wait(self.config.interval)
            finally:
                self.shutdown()


def child_main():
    """Private child entry point; the parent's pipe is its lifetime control."""
    from .cli import project
    stop=threading.Event()
    def watch_parent():
        try:os.read(0,1)
        finally:stop.set()
    with stop_signals(stop):
        threading.Thread(target=watch_parent,daemon=True).start()
        app=project()
        if not app.queue.supervision_enabled:
            raise ValueError('Enable queue supervision before running the pool')
        with SupervisedWorker(app.queue) as worker:
            while not stop.is_set():
                if not worker.tick():stop.wait(1)
    return 0


if __name__=='__main__':
    raise SystemExit(child_main())
