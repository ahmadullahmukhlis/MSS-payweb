import os
from pathlib import Path
import subprocess
import time
from unittest.mock import Mock
import pytest
from pyweb import Database,Model
from pyweb.queue import Queue
from pyweb.queue_supervision import WorkerRegistry,Worker
from pyweb.queue_pool import Pool,PoolConfig,backlog,project_lock


@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'pool.db'))
    Model.metadata.create_all(db.engine)
    q=Queue(db,supervision=True);q.register('job',lambda _:None)
    yield db,q
    db.engine.dispose()


def test_policy_and_backlog(setup):
    db,q=setup
    config=PoolConfig(minimum=1,maximum=4,jobs_per_worker=2)
    assert [config.target(n) for n in (0,1,2,3,7,100)]==[1,1,1,2,4,4]
    for opts in ({'minimum':0},{'maximum':33},{'grace':0},{'interval':True},{'jobs_per_worker':0}):
        with pytest.raises(ValueError):PoolConfig(**opts)
    q.dispatch('job',delay=999);q.dispatch('job');assert backlog(db)==1
    assert q.once() and backlog(db)==0


def test_scale_up_down_and_replacement(setup,tmp_path,monkeypatch):
    db,q=setup
    pool=Pool(db,tmp_path,PoolConfig(maximum=3,jobs_per_worker=1,down_samples=2))
    demand=[3];monkeypatch.setattr('pyweb.queue_pool.backlog',lambda _:demand[0])
    def process():
        p=Mock();p.poll.return_value=None;return p
    spawned=[]
    def start(*args,**kwargs):
        p=process();spawned.append(p);return p
    monkeypatch.setattr('pyweb.queue_pool.subprocess.Popen',start)
    for count in (1,2,3):assert pool.tick()['active']==count
    assert pool.tick()['active']==3
    demand[0]=1;assert pool.tick()['active']==3
    assert pool.tick()=={'demand':1,'target':1,'active':2,'draining':1}
    spawned[-1].stdin.close.assert_called_once()
    demand[0]=3;assert pool.tick()['active']==2
    spawned[-1].poll.return_value=0
    assert pool.tick()['active']==3 and len(spawned)==4
    spawned[0].poll.return_value=1
    assert pool.tick()['active']==3 and len(spawned)==5
    assert len(pool.exits)==1


def test_crash_budget_and_shutdown(setup,tmp_path,monkeypatch):
    db,q=setup;pool=Pool(db,tmp_path,PoolConfig(grace=1))
    for _ in range(5):
        child=Mock();child.poll.return_value=1;pool.children[child]=False
    with pytest.raises(RuntimeError,match='unexpected exits'):pool.reap()
    child=Mock();child.poll.return_value=None
    child.wait.side_effect=[subprocess.TimeoutExpired('worker',1),0]
    pool.children[child]=False;pool.shutdown()
    child.stdin.close.assert_called_once();child.kill.assert_called_once()
    assert pool.children=={} and pool.closed


@pytest.mark.skipif(os.name!='posix',reason='POSIX supervisor')
def test_lock_and_memory_database(tmp_path):
    with project_lock(tmp_path):
        with pytest.raises(ValueError,match='already holds'):
            with project_lock(tmp_path):pytest.fail('Duplicate supervisor')
    with project_lock(tmp_path):pass
    db=Database('sqlite://')
    try:
        with pytest.raises(ValueError,match='persistent database'):Pool(db,tmp_path)
    finally:db.engine.dispose()


@pytest.mark.skipif(os.name!='posix',reason='POSIX worker processes')
def test_real_child_process_and_drain(setup,tmp_path,monkeypatch):
    db,q=setup
    # Fresh interpreter loads a trusted app and connects to the same disposable DB.
    (tmp_path/'main.py').write_text('from pyweb import Database\nfrom pyweb.queue import Queue\n'
        +f'db=Database({str(db.engine.url)!r})\nqueue=Queue(db,supervision=True)\nqueue.register("job",lambda _:None)\n')
    import pyweb
    source=str(Path(pyweb.__file__).resolve().parent.parent)
    monkeypatch.setenv('PYTHONPATH',source+os.pathsep+os.environ.get('PYTHONPATH',''))
    q.dispatch('job',1)
    pool=Pool(db,tmp_path,PoolConfig(maximum=1,grace=10))
    try:
        assert pool.tick()['active']==1
        deadline=time.monotonic()+10
        while q.stats().get('done')!=1 and time.monotonic()<deadline:
            time.sleep(.05)
        assert q.stats()=={'done':1}
        assert len(WorkerRegistry(db).listing())==1
    finally:pool.shutdown()
    assert WorkerRegistry(db).listing()[0]['state']=='stopped'


@pytest.mark.skipif(os.name!='posix',reason='POSIX supervisor signals')
def test_supervisor_cli_scales_and_stops(setup,tmp_path,monkeypatch):
    import sys
    db,q=setup
    (tmp_path/'main.py').write_text('import time\nfrom pyweb import Database\nfrom pyweb.queue import Queue\n'
        +f'db=Database({str(db.engine.url)!r})\nqueue=Queue(db,supervision=True)\nqueue.register("job",lambda _:time.sleep(.5))\n')
    import pyweb
    source=str(Path(pyweb.__file__).resolve().parent.parent)
    monkeypatch.setenv('PYTHONPATH',source+os.pathsep+os.environ.get('PYTHONPATH',''))
    for _ in range(8):q.dispatch('job')
    process=subprocess.Popen([sys.executable,'-m','pyweb.cli','queue:supervise','--max-workers','2',
        '--jobs-per-worker','1','--interval','1','--down-samples','10','--grace','10'],cwd=tmp_path)
    try:
        deadline=time.monotonic()+20
        while q.stats().get('done')!=8 and time.monotonic()<deadline:
            assert process.poll() is None
            time.sleep(.1)
        assert q.stats()=={'done':8}
        rows=WorkerRegistry(db).listing()
        assert len(rows)==2 and all(row['state'] in ('busy','idle') for row in rows)
        process.terminate()
        assert process.wait(timeout=15)==0
        assert all(row['state']=='stopped' for row in WorkerRegistry(db).listing())
    finally:
        if process.poll() is None:
            process.terminate()
            try:process.wait(timeout=15)
            except subprocess.TimeoutExpired:process.kill();process.wait()
