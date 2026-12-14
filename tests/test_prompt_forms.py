from io import StringIO
from pyweb.prompts import Prompts
from pyweb.prompt_forms import Question,collect
def test_conditional_form_and_decline():
    questions=[Question("name","Name"),Question("extras","Extras",kind="confirm"),
        Question("choice","Choice",kind="select",options={"a":"A"},when=lambda a:a["extras"])]
    p=Prompts(input_stream=StringIO("Project\nno\nyes\n"),output_stream=StringIO(),interactive=True)
    assert collect(p,questions)=={"name":"Project","extras":False}
    p=Prompts(input_stream=StringIO("Project\nyes\n1\nno\n"),output_stream=StringIO(),interactive=True)
    assert collect(p,questions) is None
