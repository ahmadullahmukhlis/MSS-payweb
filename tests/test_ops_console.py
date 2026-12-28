import json
import pytest
from pyweb.console import Console
from pyweb.database import Database
from pyweb.queue import Job
from pyweb.ops_console import ReportCommand
from pyweb.orm_query_conditional_aggregate import conditional_counts


@pytest.fixture
def cli():
    db = Database("sqlite://")
    Job.__table__.create(db.engine)
    with db.transaction() as session:
        for name, due in [("a", 10), ("a", 20), ("b", 5)]:
            session.add(Job(name=name, available=due, payload="sensitive"))
    console = Console()
    def due(query, *, now):
        return conditional_counts(query, {"ready": Job.available <= now}, include_total=True)
    console.register(ReportCommand(db, "ops:due", lambda s: Job.query(s).where("name", "a"),
                                   due, clock=lambda: 15))
    yield lambda *args: console.capture("ops:due", args)
    db.engine.dispose()


def test_scoped_snapshot(cli):
    data = json.loads(cli("--json").assert_success().stdout)
    assert data["total"] == 2 and data["metrics"]["ready"] == {"count": 1, "percent": 50}


def test_replay(cli):
    assert json.loads(cli("--at", "0", "--json").stdout)["metrics"]["ready"]["count"] == 0


def test_display_filter_does_not_bypass_budget(cli):
    result = cli("--only", "total", "--max-count", "ready=0", "--json").assert_exit_code(1)
    assert json.loads(result.stdout)["exceeded"] == ["ready"]


def test_percentage_boundary(cli):
    cli("--max-percent", "ready=50").assert_success()
    cli("--max-percent", "ready=49").assert_exit_code(1)


def test_table(cli):
    cli("--only", "ready").assert_success().assert_output("ready").assert_missing_output("sensitive")


@pytest.mark.parametrize("args", [("--at", "-1"), ("--only", "missing"), ("--max-count", "ready=-1"),
                                   ("--max-percent", "ready=101")])
def test_bad_arguments(cli, args):
    cli(*args).assert_exit_code(2)
