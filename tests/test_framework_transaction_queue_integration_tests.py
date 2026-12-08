from pyweb.framework_transaction_queue_integration_tests import queue_test_environment,assert_rollback_dispatch,pending_jobs

def test_transactional_dispatch():
    with queue_test_environment() as (db,queue):
        queue.register("example",lambda data:None)
        assert_rollback_dispatch(db,queue,"example",{"id":1})
        assert pending_jobs(queue)==[]
        with db.transaction() as session:
            identity=queue.dispatch("example",{"id":2},session=session)
        assert pending_jobs(queue)==[identity]
