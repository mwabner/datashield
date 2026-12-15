import csv
import io
import json
import zipfile
import pandas as pd

FORMATS = ("csv", "tsv", "xlsx", "json", "jsonl", "parquet")
MAX_BYTES = 20 * 1024 * 1024
MAX_CELLS = 500_000

def read(data, fmt, encoding="utf-8-sig", delimiter=";", sheet=0):
    if not data or len(data) > MAX_BYTES or fmt not in FORMATS:
        raise ValueError("Dateigröße oder Format unzulässig")
    if fmt in ("csv", "tsv"):
        sep = "\t" if fmt == "tsv" else delimiter
        rows = list(csv.reader(io.StringIO(data.decode(encoding)), delimiter=sep, strict=True))
        if not rows or len(set(rows[0])) != len(rows[0]) or any(not x.strip() for x in rows[0]):
            raise ValueError("Ungültige Spalten")
        if any(len(r) != len(rows[0]) for r in rows):
            raise ValueError("Uneinheitliche Zeilen")
        df = pd.DataFrame(rows[1:], columns=rows[0]).replace("", None)
    elif fmt == "xlsx":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist()) > 100 * 1024 * 1024:
                raise ValueError("Excel-Datei zu groß")
        df = pd.read_excel(io.BytesIO(data), sheet_name=sheet, engine="openpyxl", dtype=object)
    elif fmt == "parquet":
        import pyarrow.parquet as pq
        p = pq.ParquetFile(io.BytesIO(data))
        if p.metadata.num_rows * p.metadata.num_columns > MAX_CELLS:
            raise ValueError("Zu viele Zellen")
        df = p.read().to_pandas()
    else:
        obj = [json.loads(x) for x in data.decode(encoding).splitlines() if x.strip()] if fmt == "jsonl" else json.loads(data.decode(encoding))
        if not isinstance(obj, list) or not all(isinstance(x, dict) for x in obj):
            raise ValueError("JSON muss eine Liste von Objekten sein")
        df = pd.DataFrame(obj)
    df.columns = df.columns.map(str)
    if df.empty or df.size > MAX_CELLS or not df.columns.is_unique:
        raise ValueError("Leere oder zu große Tabelle")
    if any(isinstance(v, (dict,list,tuple,bytes)) for v in df.to_numpy().flat):
        raise ValueError("Verschachtelte Werte werden noch nicht unterstützt")
    return df

def safe_cell(v):
    if isinstance(v,str) and v.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + v
    return v

def write(df, fmt, delimiter=";"):
    if fmt not in FORMATS:
        raise ValueError("Format unzulässig")
    if fmt in ("csv","tsv","xlsx"):
        df = df.map(safe_cell)
        df.columns = [safe_cell(c) for c in df.columns]
    if fmt in ("csv","tsv"):
        return df.to_csv(index=False,sep="\t" if fmt=="tsv" else delimiter).encode("utf-8-sig")
    if fmt in ("json","jsonl"):
        return df.to_json(orient="records",lines=fmt=="jsonl",force_ascii=False,date_format="iso").encode()
    out=io.BytesIO()
    if fmt=="xlsx":
        df.to_excel(out,index=False,engine="openpyxl")
    else:
        df.to_parquet(out,index=False,engine="pyarrow")
    return out.getvalue()
