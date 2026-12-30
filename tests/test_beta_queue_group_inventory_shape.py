import pytest
from pyweb.queue import Queue


@pytest.mark.parametrize("helper",["batch","chain"])
def test_group_entry_validation_precedes_database_access(helper):
    queue=Queue(object())
    queue.register("task",lambda payload:None)
    dispatch=getattr(queue,helper)
    for inventory in (None,"task",b"task",{"task":1}):
        with pytest.raises(ValueError,match="Invalid job group"):
            dispatch(inventory)
    for entry in (None,["task"],"ab",["task",1,2]):
        with pytest.raises(ValueError,match="Invalid group job"):
            dispatch([("task",1),entry])
    with pytest.raises(ValueError,match="At most 1000 jobs"):
        dispatch(("task",1) for _ in range(1001))
    with pytest.raises(ValueError,match="Empty job group"):
        dispatch(iter(()))
