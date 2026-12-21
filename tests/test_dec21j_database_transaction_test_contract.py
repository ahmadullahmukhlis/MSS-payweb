from sqlalchemy import create_engine,select,literal,false
from sqlalchemy.orm import Session

from pyweb.testing_transaction_boundaries import session_pending_counts, assert_clean_session, assert_usable_session, assert_root_transaction, session_snapshot_pair, assert_session_snapshot_unchanged, assert_snapshot_delta, assert_query_row_count, assert_query_empty, assert_query_single_row

def test_session_pending_counts():
    session=Session(create_engine('sqlite://'));session.begin()
    assert session_pending_counts(session)=={'new':0,'dirty':0,'deleted':0}


def test_assert_clean_session():
    session=Session(create_engine('sqlite://'));session.begin()
    assert assert_clean_session(session)


def test_assert_usable_session():
    session=Session(create_engine('sqlite://'));session.begin()
    assert assert_usable_session(session) is session


def test_assert_root_transaction():
    session=Session(create_engine('sqlite://'));session.begin()
    assert assert_root_transaction(session) is session


def test_session_snapshot_pair():
    session=Session(create_engine('sqlite://'));session.begin()
    assert session_snapshot_pair(session,select(literal(1)),lambda s:None)=={'before':((1,),),'after':((1,),)}


def test_assert_session_snapshot_unchanged():
    session=Session(create_engine('sqlite://'));session.begin()
    assert assert_session_snapshot_unchanged(session,select(literal(1)),lambda s:None)


def test_assert_snapshot_delta():
    session=Session(create_engine('sqlite://'));session.begin()
    assert assert_snapshot_delta(((1,),),((2,),),added=((2,),),removed=((1,),))


def test_assert_query_row_count():
    session=Session(create_engine('sqlite://'));session.begin()
    assert assert_query_row_count(session,select(literal(1)),1)==1


def test_assert_query_empty():
    session=Session(create_engine('sqlite://'));session.begin()
    assert assert_query_empty(session,select(literal(1)).where(false()))


def test_assert_query_single_row():
    session=Session(create_engine('sqlite://'));session.begin()
    assert assert_query_single_row(session,select(literal(1)),(1,))==(1,)
