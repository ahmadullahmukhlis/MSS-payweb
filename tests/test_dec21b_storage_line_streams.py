from pyweb.filesystem import Storage

def test_put_lines(tmp_path):
    disk=Storage(tmp_path)
    disk.put_text('sample','a\nb\n')
    assert disk.put_lines('lines',['a','b'])==4; assert disk.get('lines')==b'a\nb\n'

def test_get_lines(tmp_path):
    disk=Storage(tmp_path)
    disk.put_text('sample','a\nb\n')
    assert disk.get_lines('sample')==['a','b']

def test_iter_lines(tmp_path):
    disk=Storage(tmp_path)
    disk.put_text('sample','a\nb\n')
    assert list(disk.iter_lines('sample'))==['a','b']

def test_put_json_lines(tmp_path):
    disk=Storage(tmp_path)
    disk.put_text('sample','a\nb\n')
    disk.put_json_lines('records',[{'id':1}]); assert disk.get('records')==b'{"id":1}\n'

def test_get_json_lines(tmp_path):
    disk=Storage(tmp_path)
    disk.put_text('sample','a\nb\n')
    disk.put_text('records','{"id":1}\n'); assert disk.get_json_lines('records')==[{'id':1}]

def test_iter_json_lines(tmp_path):
    disk=Storage(tmp_path)
    disk.put_text('sample','a\nb\n')
    disk.put_text('records','{"id":1}\n'); assert list(disk.iter_json_lines('records'))==[{'id':1}]

def test_count_lines(tmp_path):
    disk=Storage(tmp_path)
    disk.put_text('sample','a\nb\n')
    assert disk.count_lines('sample')==2

def test_read_line(tmp_path):
    disk=Storage(tmp_path)
    disk.put_text('sample','a\nb\n')
    assert disk.read_line('sample',1)=='b'

def test_is_empty_file(tmp_path):
    disk=Storage(tmp_path)
    disk.put_text('sample','a\nb\n')
    disk.create_empty('empty'); assert disk.is_empty_file('empty')

def test_same_content(tmp_path):
    disk=Storage(tmp_path)
    disk.put_text('sample','a\nb\n')
    disk.copy('sample','copy'); assert disk.same_content('sample','copy')
