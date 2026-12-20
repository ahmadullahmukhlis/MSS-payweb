from pyweb.csv_export import csv_rows
def test_csv():
    assert list(csv_rows([],['a']))==['a\r\n']
    assert list(csv_rows([{'a':'x,y'}],['a']))[1]=='"x,y"\r\n'
    assert list(csv_rows([{'a':'=1'}],['a']))[1]=="'=1\r\n"
    assert list(csv_rows([{}],['a']))[1]=='""\r\n'
    assert list(csv_rows([{'a':'=1'}],['a'],spreadsheet_safe=False))[1]=='=1\r\n'
