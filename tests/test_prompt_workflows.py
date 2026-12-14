import io
import pytest
from pyweb.prompt_workflows import SearchPrompts

def test_search_narrows_choices():
    output=io.StringIO()
    p=SearchPrompts(input_stream=io.StringIO('alp\n'),output_stream=output,interactive=True)
    assert p.search('Project',{'a':'Alpha','b':'Beta'})=='a'
    assert 'Beta' not in output.getvalue()

def test_progress_reports_completed_items_only():
    output=io.StringIO()
    p=SearchPrompts(output_stream=output,interactive=False)
    seen=[]
    assert p.progress('Build',[1,2],seen.append,total=2)==2
    assert seen==[1,2]
    assert output.getvalue()=='Build: 1/2\nBuild: 2/2\n'
    with pytest.raises(ValueError):
        p.progress('Build',[1,2],seen.append,total=1)
