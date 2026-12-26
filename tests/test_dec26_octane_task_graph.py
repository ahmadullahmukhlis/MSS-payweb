import asyncio
from contextvars import ContextVar
import pytest
from pyweb.octane_task_graph import Task, TaskGraph


async def one(deps):
    return 1


def run(graph, **options):
    return asyncio.run(graph.run(**options))


def test_dependencies():
    async def add(deps):
        return deps["a"] + 2
    graph = TaskGraph({"b": Task(add, ("a",)), "a": Task(one)})
    assert graph.layers() == (("a",), ("b",))
    assert run(graph).require() == {"b": 3, "a": 1}


def test_unknown_dependency():
    with pytest.raises(ValueError):
        TaskGraph({"a": Task(one, ("missing",))})


def test_cycle():
    with pytest.raises(ValueError):
        TaskGraph({"a": Task(one, ("b",)), "b": Task(one, ("a",))})


def test_target_closure():
    graph = TaskGraph({"a": Task(one), "b": Task(one, ("a",)), "c": Task(one)})
    assert run(graph, targets=["b"]).results == {"a": 1, "b": 1}


def test_failures_skip_dependents():
    async def fail(deps):
        raise ValueError("failed")
    graph = TaskGraph({"a": Task(fail), "b": Task(one, ("a",)), "c": Task(one)})
    result = run(graph)
    assert isinstance(result.errors["a"], ValueError)
    assert result.skipped == {"b": ("a",)}
    assert result.results == {"c": 1}
    with pytest.raises(RuntimeError):
        result.require()


def test_task_deadline():
    async def slow(deps):
        await asyncio.sleep(1)
    result = run(TaskGraph({"a": Task(slow, timeout=0.01)}))
    assert isinstance(result.errors["a"], TimeoutError)


def test_graph_deadline():
    async def slow(deps):
        await asyncio.sleep(1)
    result = run(TaskGraph({"a": Task(slow), "b": Task(one, ("a",))}), timeout=0.01)
    assert not result.successful
    assert isinstance(result.errors["a"], TimeoutError)


def test_context_isolation():
    var = ContextVar("request", default="empty")
    var.set("private")
    async def read(deps):
        return var.get()
    assert run(TaskGraph({"a": Task(read)})).results == {"a": "empty"}


def test_workers():
    active = peak = 0
    async def job(deps):
        nonlocal active, peak
        active += 1
        peak = max(active, peak)
        await asyncio.sleep(0.01)
        active -= 1
    run(TaskGraph({str(i): Task(job) for i in range(5)}, workers=2))
    assert peak == 2


def test_dependency_mapping_readonly():
    async def mutate(deps):
        deps["a"] = 2
    result = run(TaskGraph({"a": Task(one), "b": Task(mutate, ("a",))}))
    assert isinstance(result.errors["b"], TypeError)
