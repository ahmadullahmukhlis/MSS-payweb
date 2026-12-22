from pyweb.support_semantic_version_contract import *

def test_version_parse():
    assert version_parse('1.2.3-alpha+build') == ((1,2,3),('alpha',),('build',))


def test_version_core():
    assert version_core('1.2.3') == (1,2,3)


def test_version_prerelease():
    assert version_prerelease('1.2.3-rc.1') == ('rc','1')


def test_version_build():
    assert version_build('1.2.3+abc') == ('abc',)


def test_version_stable():
    assert version_stable('1.2.3') == True


def test_version_compare():
    assert version_compare('1.2.3-rc.2','1.2.3-rc.10') == -1


def test_version_bump():
    assert version_bump('1.2.3','minor') == '1.3.0'


def test_version_without_build():
    assert version_without_build('1.2.3+abc') == '1.2.3'


def test_version_sort():
    assert version_sort(['2.0.0','1.0.0']) == ['1.0.0','2.0.0']


def test_version_in_range():
    assert version_in_range('1.2.3','1.0.0','2.0.0') == True
