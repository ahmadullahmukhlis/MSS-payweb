from pyweb.deployment_conditional_environment import *
P={"dev":["DB_URL"],"prod":["DB_URL","SECRET"]}
E={"DB_URL":"local","SECRET":"hidden"}

def test_profile_fields():
    assert profile_fields("prod",P)==("DB_URL","SECRET")

def test_profile_missing():
    assert profile_missing({"DB_URL":"x"},"prod",P)==("SECRET",)

def test_profile_report():
    assert profile_report(E,"prod",P)["ready"]

def test_profile_all_reports():
    assert len(profile_all_reports(E,P))==2

def test_profile_difference():
    assert profile_difference("dev","prod",P)["added"]==("SECRET",)

def test_profile_shared_fields():
    assert profile_shared_fields(P)==("DB_URL",)

def test_profile_require_ready():
    assert profile_require_ready(E,"dev",P)["ready"]

def test_profile_select():
    assert profile_select(E,"dev",P)=={"DB_URL":"local"}

def test_profile_unknown():
    assert profile_unknown({"DB_URL":"x","DB_OTHER":"x"},"dev",P,prefix="DB_")==("DB_OTHER",)

def test_profile_extend():
    assert profile_extend(P,"dev",["CACHE"])["dev"]==("DB_URL","CACHE")
