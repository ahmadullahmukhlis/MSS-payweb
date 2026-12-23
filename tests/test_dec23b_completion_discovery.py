from pyweb.cli_shell_completion import *
import argparse
def parsers():
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument("--resource",action="store_true")
    return {"make:controller":p,"make:model":p}
def test_completion_namespaces(tmp_path):
    assert completion_namespaces(parsers())==("make",)

def test_completion_namespace_commands(tmp_path):
    assert len(completion_namespace_commands(parsers(),"make"))==2

def test_completion_option_commands(tmp_path):
    assert len(completion_option_commands(parsers(),"--resource"))==2

def test_completion_shared_options(tmp_path):
    assert completion_shared_options(parsers(),["make:model","make:controller"])==("--resource",)

def test_completion_unique_options(tmp_path):
    assert completion_unique_options(parsers(),"make:model")==()

def test_completion_stats(tmp_path):
    assert completion_stats(parsers())=={"commands":2,"options":1,"namespaces":1}

def test_completion_script_digest(tmp_path):
    assert len(completion_script_digest("bash",parsers()))==64

def test_completion_script_verify(tmp_path):
    assert completion_script_verify("bash",parsers(),completion_script_digest("bash",parsers()))

def test_completion_write_script(tmp_path):
    assert completion_write_script("fish",parsers(),tmp_path/"pyweb.fish").exists()

def test_completion_verify_file(tmp_path):
    assert (completion_write_script("bash",parsers(),tmp_path/"completion"),completion_verify_file("bash",parsers(),tmp_path/"completion"))[1]
