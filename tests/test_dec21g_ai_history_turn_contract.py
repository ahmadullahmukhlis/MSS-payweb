from pyweb.ai_chat_turn_history_window import split_history, history_turn_count, history_complete, latest_turn, append_user_turn, append_assistant_turn, replace_system_message, history_last_turns, history_content_free_report, history_for_completion

def test_split_history():
    messages=[{'role':'user','content':'question'},{'role':'assistant','content':'answer'}]
    assert split_history(messages)[1][0][0]['role']=='user'


def test_history_turn_count():
    messages=[{'role':'user','content':'question'},{'role':'assistant','content':'answer'}]
    assert history_turn_count(messages)==1


def test_history_complete():
    messages=[{'role':'user','content':'question'},{'role':'assistant','content':'answer'}]
    assert history_complete(messages)


def test_latest_turn():
    messages=[{'role':'user','content':'question'},{'role':'assistant','content':'answer'}]
    assert latest_turn(messages)[-1]['content']=='answer'


def test_append_user_turn():
    messages=[{'role':'user','content':'question'},{'role':'assistant','content':'answer'}]
    assert append_user_turn(messages,'next')[-1]['content']=='next'


def test_append_assistant_turn():
    messages=[{'role':'user','content':'question'},{'role':'assistant','content':'answer'}]
    assert append_assistant_turn([{'role':'user','content':'q'}],'a')[-1]['role']=='assistant'


def test_replace_system_message():
    messages=[{'role':'user','content':'question'},{'role':'assistant','content':'answer'}]
    assert replace_system_message(messages,'instructions')[0]['role']=='system'


def test_history_last_turns():
    messages=[{'role':'user','content':'question'},{'role':'assistant','content':'answer'}]
    assert history_last_turns(messages,1)==messages


def test_history_content_free_report():
    messages=[{'role':'user','content':'question'},{'role':'assistant','content':'answer'}]
    assert history_content_free_report(messages)=={'system':False,'turns':1,'complete':1,'pending':False}


def test_history_for_completion():
    messages=[{'role':'user','content':'question'},{'role':'assistant','content':'answer'}]
    assert history_for_completion([{'role':'user','content':'q'}])[-1]['content']=='q'
