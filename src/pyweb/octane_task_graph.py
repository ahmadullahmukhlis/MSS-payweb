"""Bounded dependency-aware async application tasks for long-running workers."""
import asyncio
from contextvars import Context
from dataclasses import dataclass
from types import MappingProxyType
import math
import re

_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}")


@dataclass(frozen=True)
class Task:
    run: object
    requires: tuple = ()
    timeout: float | None = None


@dataclass(frozen=True)
class TaskGraphResult:
    results: dict
    errors: dict
    skipped: dict

    @property
    def successful(self):
        return not self.errors and not self.skipped

    def require(self):
        if not self.successful:
            raise RuntimeError("Task graph did not complete")
        return dict(self.results)


class TaskGraph:
    """Callbacks receive an immutable mapping of direct dependency results.

    The graph executes in isolated contexts, within one cooperative deadline.
    Dependencies' result objects are shared by reference; callbacks must not
    mutate them. No automatic retries or persistence are performed.
    """

    def __init__(self, tasks, *, workers=4):
        if not isinstance(tasks, dict) or not 1 <= len(tasks) <= 128:
            raise ValueError("Invalid graph size")
        if type(workers) is not int or not 1 <= workers <= 32:
            raise ValueError("Invalid worker count")
        checked = {}
        for name, task in tasks.items():
            if not isinstance(name, str) or not _NAME.fullmatch(name) or not isinstance(task, Task) or not callable(task.run):
                raise ValueError("Invalid task")
            if not isinstance(task.requires, (tuple, list)) or any(not isinstance(dep, str) for dep in task.requires):
                raise ValueError("Invalid task dependencies")
            deps = tuple(task.requires)
            if len(deps) != len(set(deps)) or name in deps or not set(deps) <= tasks.keys():
                raise ValueError("Invalid task dependencies")
            if task.timeout is not None:
                self._deadline(task.timeout)
            checked[name] = Task(task.run, deps, task.timeout)
        self.tasks = MappingProxyType(checked)
        self.workers = workers
        self.layers()

    @staticmethod
    def _deadline(seconds):
        if type(seconds) not in (int, float) or not math.isfinite(seconds) or not 0 < seconds <= 3600:
            raise ValueError("Invalid task deadline")
        return seconds

    def layers(self, targets=None):
        chosen = set(self.tasks) if targets is None else self._closure(targets)
        remaining = set(chosen)
        completed = set()
        layers = []
        while remaining:
            ready = tuple(name for name in self.tasks if name in remaining and set(self.tasks[name].requires) <= completed)
            if not ready:
                raise ValueError("Cyclic task dependencies")
            layers.append(ready)
            completed.update(ready)
            remaining.difference_update(ready)
        return tuple(layers)

    def _closure(self, targets):
        if not isinstance(targets, (tuple, list)) or not targets or any(not isinstance(n, str) for n in targets):
            raise ValueError("Invalid task targets")
        if len(set(targets)) != len(targets) or not set(targets) <= self.tasks.keys():
            raise ValueError("Invalid task targets")
        selected = set()
        pending = list(targets)
        while pending:
            name = pending.pop()
            if name not in selected:
                selected.add(name)
                pending.extend(self.tasks[name].requires)
        return selected

    async def run(self, *, targets=None, timeout=30):
        timeout = self._deadline(timeout)
        layers = self.layers(targets)
        selected = tuple(name for layer in layers for name in layer)
        results, errors, skipped = {}, {}, {}
        semaphore = asyncio.Semaphore(self.workers)

        async def invoke(name):
            task = self.tasks[name]
            async with semaphore:
                try:
                    values = MappingProxyType({dep: results[dep] for dep in task.requires})
                    async with asyncio.timeout(task.timeout):
                        results[name] = await task.run(values)
                except Exception as exc:
                    errors[name] = exc
                except asyncio.CancelledError:
                    # Self-cancellation is a task failure; parent cancellation
                    # still propagates through TaskGroup and the outer deadline.
                    errors[name] = asyncio.CancelledError()
                    raise

        try:
            async with asyncio.timeout(timeout):
                for layer in layers:
                    async with asyncio.TaskGroup() as group:
                        for name in layer:
                            blocked = tuple(dep for dep in self.tasks[name].requires if dep not in results)
                            if blocked:
                                skipped[name] = blocked
                            else:
                                group.create_task(invoke(name), context=Context())
        except TimeoutError:
            for name in selected:
                if name not in results and name not in errors and name not in skipped:
                    errors[name] = TimeoutError("Graph deadline exceeded")
            for name, error in tuple(errors.items()):
                if isinstance(error, asyncio.CancelledError):
                    errors[name] = TimeoutError("Graph deadline exceeded")
        return TaskGraphResult(
            {name: results[name] for name in self.tasks if name in results},
            {name: errors[name] for name in self.tasks if name in errors},
            {name: skipped[name] for name in self.tasks if name in skipped},
        )

    async def run_ready(self, *, targets=None, timeout=30):
        """Schedule each task as soon as its direct dependencies complete.

        Unlike run(), independent slow tasks do not hold up a ready chain.
        All tasks are owned by this call and cancelled on exit. Result values
        remain shared by reference and must be treated as immutable.
        """
        timeout=self._deadline(timeout)
        chosen=set(self.tasks) if targets is None else self._closure(targets)
        pending={name for name in self.tasks if name in chosen}
        results,errors,skipped={},{},{}
        active={}
        async def invoke(name):
            task=self.tasks[name]
            values=MappingProxyType({dep:results[dep] for dep in task.requires})
            timer=asyncio.timeout(task.timeout)
            async with timer:value=await task.run(values)
            if timer.expired():raise TimeoutError("Task deadline exceeded")
            return value
        def propagate():
            changed=True
            while changed:
                changed=False
                for name in self.tasks:
                    if name not in pending:continue
                    blocked=tuple(dep for dep in self.tasks[name].requires if dep in errors or dep in skipped)
                    if blocked:
                        skipped[name]=blocked;pending.remove(name);changed=True
        def harvest(done):
            for name in self.tasks:
                task=active.get(name)
                if task not in done:continue
                del active[name]
                try:results[name]=task.result()
                except asyncio.CancelledError:errors[name]=asyncio.CancelledError("Task cancelled")
                except Exception as exc:errors[name]=exc
        timer=asyncio.timeout(timeout)
        try:
            async with timer:
                while pending or active:
                    propagate()
                    for name in self.tasks:
                        if len(active)>=self.workers:break
                        if name in pending and all(dep in results for dep in self.tasks[name].requires):
                            pending.remove(name)
                            active[name]=asyncio.create_task(invoke(name),context=Context())
                    if not active:
                        if pending:raise RuntimeError("Unreachable task dependency")
                        break
                    done,_=await asyncio.wait(active.values(),return_when=asyncio.FIRST_COMPLETED)
                    harvest(done)
        except TimeoutError:
            if not timer.expired():raise
            harvest({task for task in active.values() if task.done()})
            for name in active:errors[name]=TimeoutError("Graph deadline exceeded")
            propagate()
            for name in pending:errors[name]=TimeoutError("Task not started before graph deadline")
        finally:
            for task in active.values():task.cancel()
            if active:await asyncio.gather(*active.values(),return_exceptions=True)
        return TaskGraphResult(
            {name:results[name] for name in self.tasks if name in results},
            {name:errors[name] for name in self.tasks if name in errors},
            {name:skipped[name] for name in self.tasks if name in skipped})
