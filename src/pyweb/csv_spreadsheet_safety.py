import csv
import io

_PREFIXES=('=','+','-','@','\t','\r','\n')

def cell_risky(value):
    return isinstance(value,str) and (value.startswith(_PREFIXES) or value.lstrip().startswith(_PREFIXES[:4]))


def safe_cell(value):
    return "'"+value if cell_risky(value) else value


def safe_row(row):
    return [safe_cell(value) for value in row]


def safe_rows(rows):
    return (safe_row(row) for row in rows)


def risky_columns(row):
    return [i for i,value in enumerate(row) if cell_risky(value)]


def risky_count(rows):
    return sum(len(risky_columns(row)) for row in rows)


def safe_mapping(row):
    return {key:safe_cell(value) for key,value in row.items()}


def safe_csv(rows):
    out=io.StringIO(newline='')
    csv.writer(out).writerows(safe_rows(rows))
    return out.getvalue()


def safe_dict_csv(rows,fields):
    fields=tuple(fields)
    out=io.StringIO(newline='')
    writer=csv.writer(out)
    writer.writerow(safe_row(fields))
    writer.writerows(safe_row(row.get(key) for key in fields) for row in rows)
    return out.getvalue()


def reject_risky_row(row):
    row=list(row)
    if risky_columns(row): raise ValueError('Potential spreadsheet formula')
    return row
