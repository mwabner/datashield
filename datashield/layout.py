import pandas as pd
from .engine import ACTIONS, hits

def compile_layout(rows, columns):
    if len(rows)!=len(columns) or set(r["source"] for r in rows)!=set(columns):
        raise ValueError("Feldliste unvollständig")
    selected=[r for r in rows if r["include"] and r["action"]!="drop"]
    names=[str(r["target"]).strip() for r in selected]
    if not names or len(set(names))!=len(names) or any(not n or hits(n) for n in names):
        raise ValueError("Ausgabenamen leer, doppelt oder sensibel")
    if any(r["action"] not in ACTIONS for r in rows):
        raise ValueError("Unbekannte Aktion")
    selected.sort(key=lambda r:int(r["position"]))
    rules={r["source"]:r["action"] if r["include"] else "drop" for r in rows}
    params={r["source"]:{"width":int(r["width"]),"prefix":int(r["prefix"])} for r in selected}
    if any(not 1<=p["width"]<=100000 or not 1<=p["prefix"]<=4 for p in params.values()):
        raise ValueError("Parameter außerhalb des Bereichs")
    return rules,params,{r["source"]:str(r["target"]).strip() for r in selected}

def output_layout(out, mapping):
    return out[list(mapping)].rename(columns=mapping)

def protected_preview(df, limit=10):
    return df.head(limit).map(lambda v: None if pd.isna(v) else "••••")
