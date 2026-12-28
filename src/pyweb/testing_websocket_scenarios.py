import json
from itertools import islice
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

def websocket_test_path(path):
    if not isinstance(path,str) or not path.startswith('/') or path.startswith('//') or '\\' in path or '#' in path or len(path)>4096 or any(ord(c)<=32 or ord(c)==127 for c in path):raise ValueError('Invalid WebSocket path')
    return path

def websocket_step(action,value=None):
    if action not in ('send_json','receive_json','send_text','receive_text','send_bytes','receive_bytes','close','disconnect'):raise ValueError('Unknown WebSocket action')
    if action.endswith('_json'):
        raw=json.dumps(value,allow_nan=False).encode()
        if len(raw)>1048576:raise ValueError('JSON budget exceeded')
        value=json.loads(raw)
    elif action.endswith('_text'):
        if not isinstance(value,str) or len(value.encode())>1048576:raise ValueError('Invalid text frame')
    elif action.endswith('_bytes'):
        if type(value) is not bytes or len(value)>1048576:raise ValueError('Invalid binary frame')
    elif type(value) is not int or not 1000<=value<=4999:raise ValueError('Invalid close code')
    return action,value

def websocket_script(steps,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError('Invalid script budget')
    rows=tuple(islice(steps,maximum+1))
    if len(rows)>maximum:raise ValueError('Script budget exceeded')
    result=tuple(websocket_step(*step) for step in rows)
    if any(action in ('close','disconnect') for action,_ in result[:-1]):raise ValueError('Close must be last')
    return result

def websocket_assert_frame(actual,expected):
    if type(actual) is not type(expected) or actual!=expected:raise AssertionError('Unexpected WebSocket frame')
    return actual

def websocket_assert_disconnect(socket,expected):
    try:socket.receive_text()
    except WebSocketDisconnect as exc:
        if exc.code!=expected:raise AssertionError('Unexpected WebSocket close code') from None
        return exc.code
    raise AssertionError('Expected WebSocket disconnect')

def websocket_execute(socket,steps,*,maximum=100):
    rows=websocket_script(steps,maximum=maximum);result=[]
    for action,value in rows:
        if action.startswith('send_'):getattr(socket,action)(value)
        elif action.startswith('receive_'):result.append(websocket_assert_frame(getattr(socket,action)(),value))
        elif action=='close':socket.close(code=value)
        else:result.append(websocket_assert_disconnect(socket,value))
    return tuple(result)

def websocket_scenario(app,path,steps,*,headers=None,subprotocols=None,maximum=100):
    path=websocket_test_path(path);rows=websocket_script(steps,maximum=maximum)
    with TestClient(app) as client:
        with client.websocket_connect(path,headers=dict(headers) if headers is not None else {},subprotocols=subprotocols) as socket:return websocket_execute(socket,rows,maximum=maximum)

def websocket_expect_denied(app,path,*,code=1008,headers=None):
    path=websocket_test_path(path);websocket_step('disconnect',code)
    try:
        with TestClient(app) as client:
            with client.websocket_connect(path,headers=dict(headers) if headers is not None else {}):pass
    except WebSocketDisconnect as exc:
        if exc.code==code:return code
        raise AssertionError('Unexpected denial code') from None
    raise AssertionError('WebSocket connection accepted')

def websocket_scenario_batch(app,scenarios,*,maximum=20):
    if not isinstance(scenarios,dict) or not 1<=len(scenarios)<=maximum<=100 or any(not isinstance(n,str) or not isinstance(v,dict) or not {'path','steps'}<=v.keys() for n,v in scenarios.items()):raise ValueError('Invalid scenario batch')
    return {name:websocket_scenario(app,**row) for name,row in scenarios.items()}

def websocket_echo_script(messages,*,close_code=1000,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=500:raise ValueError('Invalid message budget')
    rows=tuple(islice(messages,maximum+1))
    if len(rows)>maximum:raise ValueError('Message budget exceeded')
    return tuple(step for value in rows for step in (websocket_step('send_json',value),websocket_step('receive_json',value)))+(websocket_step('disconnect',close_code),)
