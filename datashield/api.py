"""Lokale Web-API. Start: python -m datashield.api"""
import hashlib
import json
import os
import secrets
import threading
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .connectors import MAX_BYTES, read, write
from .engine import profile, transform, validate
from .layout import compile_layout, output_layout

LOCAL_HOSTS = {"127.0.0.1", "localhost"}
MAX_SESSIONS = 4  # shortcut: Daten liegen im Arbeitsspeicher eines Prozesses, für Mehrbenutzerbetrieb ersetzen
SESSIONS = {}
LOCK = threading.RLock()  # shortcut: ein Lock für alles, reicht für einen lokalen Benutzer
CSP = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'"

app = FastAPI(title="DataShield", version="0.4.0", docs_url=None, redoc_url=None)


@app.middleware("http")
async def local_only(request: Request, call_next):
    host = request.headers.get("host", "")
    origin = request.headers.get("origin")
    if host.rsplit(":", 1)[0] not in LOCAL_HOSTS or (origin and origin != f"http://{host}"):
        return JSONResponse({"detail": "Nur lokaler Zugriff."}, 403)
    if request.method in ("POST", "PUT") and request.url.path.startswith("/api/"):
        if "chunked" in request.headers.get("transfer-encoding", ""):
            return JSONResponse({"detail": "Länge der Anfrage fehlt."}, 411)
        length = request.headers.get("content-length") or "0"
        if not length.isdigit() or int(length) > MAX_BYTES + 64 * 1024:
            return JSONResponse({"detail": "Datei größer als 20 MiB."}, 413)
    if request.method == "PUT" and request.url.path == "/api/config":
        # Vor der Eingabeprüfung: auch eine abgelehnte Konfiguration ist eine Änderung.
        with LOCK:
            found = SESSIONS.get(request.headers.get("x-datashield-session", ""))
            if found:
                invalidate(found)
    response = await call_next(request)
    response.headers.update({"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff",
                             "Referrer-Policy": "no-referrer"})
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):  # die Standardantwort würde Eingabewerte wiederholen
    return JSONResponse({"detail": "Ungültige Eingabe."}, 422)


class FieldRule(BaseModel):
    source: str
    include: bool
    action: str
    target: str = Field(max_length=200)
    position: int
    width: int
    prefix: int


class Config(BaseModel):
    fields: list[FieldRule]
    mode: Literal["analytics", "ki"]
    domain: str = Field(min_length=1, max_length=100)
    k: int = Field(ge=2, le=100)
    qi: list[str]
    output: Literal["csv", "tsv", "xlsx", "json", "jsonl", "parquet"]
    delimiter: Literal[";", ",", "|", "\t"]
    filename: str = Field(max_length=200)


class Mode(BaseModel):
    mode: Literal["analytics", "ki"]


class Reveal(BaseModel):
    reveal: bool = False


class Approval(BaseModel):
    revision: int
    purpose: str = Field(max_length=500)
    confirmed: bool


class Export(BaseModel):
    revision: int
    purpose: str = Field(max_length=500)


def session(x_datashield_session: str = Header("")):
    with LOCK:
        found = SESSIONS.pop(x_datashield_session, None)
        if found is not None:
            SESSIONS[x_datashield_session] = found  # zuletzt benutzt ans Ende, verdrängt wird die älteste
    if found is None:
        raise HTTPException(401, "Sitzung abgelaufen. Seite neu laden und Datei erneut wählen.")
    return found


def invalidate(s):
    """Jede Änderung: neue Revision, keine Prüfung, keine Freigabe."""
    s["revision"] += 1
    s["config"] = s["result"] = s["approval"] = None


def fingerprint(s, purpose):
    parts = [s["data"], s["config"].model_dump(), hashlib.sha256(s["key"]).hexdigest(), purpose]
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def new_key():
    keyhex = os.getenv("DATASHIELD_KEY_HEX")
    try:
        key = bytes.fromhex(keyhex) if keyhex else secrets.token_bytes(32)
        if len(key) < 32:
            raise ValueError
    except ValueError:
        raise HTTPException(500, "DATASHIELD_KEY_HEX ist ungültig.")
    return key


def described(df, info):
    fields = [dict(source=c, include=p["action"] != "drop", action=p["action"], target=c,
                   position=i + 1, width=10, prefix=3) for i, (c, p) in enumerate(info.items())]
    return {"rows": len(df), "fields": fields, "info": info,
            "qi": [c for c, p in info.items() if p["class"] == "quasi" and p["action"] != "drop"]}


def require(s, key):
    if s.get(key) is None:
        raise HTTPException(409, "Stand ist veraltet. Bitte neu prüfen.")


@app.post("/api/session")
def open_session():
    with LOCK:
        while len(SESSIONS) >= MAX_SESSIONS:
            del SESSIONS[next(iter(SESSIONS))]
        sid = secrets.token_urlsafe(32)
        SESSIONS[sid] = dict(key=new_key(), revision=0, df=None, config=None, result=None, approval=None)
    return {"session": sid}


@app.delete("/api/session")
def close_session(x_datashield_session: str = Header("")):
    with LOCK:
        SESSIONS.pop(x_datashield_session, None)
    return {}


@app.post("/api/data")
def load_data(s=Depends(session), file: UploadFile | None = File(None), format: str = Form("csv"),
              encoding: Literal["utf-8-sig", "cp1252", "latin1"] = Form("utf-8-sig"),
              delimiter: Literal[";", ",", "|", "\t"] = Form(";"), sheet: int = Form(0, ge=0),
              mode: Literal["analytics", "ki"] = Form("analytics"), demo: bool = Form(False)):
    with LOCK:
        invalidate(s)
        s["df"] = None
        if demo:
            raw = ("customer_id;name;email;age;revenue\n" + "\n".join(
                f"{i};Test Person {i};demo{i}@example.invalid;{50+i%5};{100+i}" for i in range(1, 11))).encode()
            format, encoding, delimiter, sheet = "csv", "utf-8-sig", ";", 0
        else:
            raw = file.file.read(MAX_BYTES + 1) if file else b""
        try:
            df = read(raw, format, encoding, delimiter, sheet)
            info = profile(df, mode)
        except Exception:
            raise HTTPException(400, "Import fehlgeschlagen. Format, Größe und Struktur prüfen.")
        s["df"], s["profiles"] = df, {mode: info}
        s["data"] = hashlib.sha256(raw + repr((format, encoding, delimiter, sheet)).encode()).hexdigest()
    return described(df, info)


def profiled(s, mode):
    """Die Analyse hängt nur von Daten und Profil ab, also einmal je Datei rechnen."""
    if mode not in s["profiles"]:
        s["profiles"][mode] = profile(s["df"], mode)
    return s["profiles"][mode]


@app.post("/api/profile")
def reprofile(body: Mode, s=Depends(session)):
    with LOCK:
        invalidate(s)
        require(s, "df")
        return described(s["df"], profiled(s, body.mode))


def checked(s, reviewed):
    c = s["config"]
    r = s["result"]
    return validate(s["df"], r["out"], r["rules"], r["info"], c.qi, c.k, reviewed, c.mode)


@app.put("/api/config")
def set_config(body: Config, request: Request, s=Depends(session)):
    with LOCK:
        require(s, "df")
        invalidate(s)  # zweite Revision: gleichzeitige Anfragen dürfen keine teilen
        df = s["df"]
        try:
            rows = [f.model_dump() for f in body.fields]
            rules, params, mapping = compile_layout(rows, df.columns)
            out = transform(df, rules, s["key"], body.domain, params=params)
            s["result"] = dict(out=out, rules=rules, mapping=mapping, info=profiled(s, body.mode))
            s["config"] = body
            report = checked(s, True)
        except Exception:
            s["config"] = s["result"] = None
            raise HTTPException(422, "Regeln nicht anwendbar. Ausgabenamen, Parameter und Datentypen prüfen.")
        return {"revision": s["revision"], "report": report}


def text(v):
    return None if pd.isna(v) else str(v)


@app.post("/api/preview")
def preview(body: Reveal, s=Depends(session)):
    with LOCK:
        require(s, "config")
        df, r = s["df"].head(10), s["result"]
        kept = list(r["mapping"])
        order = kept + [c for c in df.columns if c not in kept]

        def show(v):
            return v if body.reveal or v is None else "••••"

        rows = []
        for i in range(len(df)):
            row = []
            for c in order:
                before = text(df[c].iloc[i])
                after = text(r["out"][c].iloc[i]) if c in kept else None
                row.append({"before": show(before), "after": show(after), "changed": before != after})
            rows.append(row)
        columns = [{"source": c, "target": r["mapping"].get(c), "action": r["rules"][c]} for c in order]
        return {"columns": columns, "rows": rows, "total": len(s["df"])}


@app.post("/api/approve")
def approve(body: Approval, s=Depends(session)):
    with LOCK:
        s["approval"] = None
        require(s, "config")
        if body.revision != s["revision"] or not body.confirmed or not body.purpose.strip():
            raise HTTPException(409, "Freigabe braucht aktuellen Stand, Zweck und Bestätigung.")
        if checked(s, True)["blocks"]:
            raise HTTPException(409, "Export gesperrt. Siehe Prüfung.")
        s["approval"] = fingerprint(s, body.purpose)
    return {}


@app.delete("/api/approve")
def revoke(s=Depends(session)):
    with LOCK:
        s["approval"] = None
    return {}


@app.post("/api/export")
def export(body: Export, s=Depends(session)):
    with LOCK:
        require(s, "approval")
        if body.revision != s["revision"] or s["approval"] != fingerprint(s, body.purpose) or checked(s, True)["blocks"]:
            raise HTTPException(409, "Freigabe ist ungültig. Bitte neu prüfen und freigeben.")
        c = s["config"]
        try:
            payload = write(output_layout(s["result"]["out"], s["result"]["mapping"]), c.output, c.delimiter)
        except Exception:  # ein Traceback im Log könnte Werte enthalten
            raise HTTPException(422, "Export fehlgeschlagen. Ausgabeformat und Werte prüfen.")
    name = "".join(x for x in c.filename if x.isascii() and (x.isalnum() or x in "_-"))[:80] or "datashield_export"
    return Response(payload, media_type="application/octet-stream",
                    headers={"Content-Disposition": f'attachment; filename="{name}.{c.output}"'})


@app.get("/api/report")
def report(s=Depends(session)):
    with LOCK:
        require(s, "config")
        r = checked(s, s["approval"] is not None)
    return {"Status": "Gesperrt" if r["blocks"] else "Manuell geprüft", "Sperrgründe": r["blocks"],
            "Gründe je Feld": r["field_blocks"], "Warnungen": r["warnings"], "Datensätze": r["rows"],
            "Ausgabefelder": r["columns"], "Kleinste Gruppe": r["min_group"],
            "Kennzahlen": {c: {"Summe vorher": v["sum_before"], "Summe nachher": v["sum_after"],
                               "Fehlwerte vorher": v["nulls_before"], "Fehlwerte nachher": v["nulls_after"]}
                           for c, v in r["utility"].items()},
            "Hinweis": r["notice"]}


WEB = Path(__file__).with_name("web")
if WEB.is_dir():
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")


def main():
    import uvicorn
    uvicorn.run(app, host=os.getenv("DATASHIELD_HOST", "127.0.0.1"),
                port=int(os.getenv("DATASHIELD_PORT", "8000")))


if __name__ == "__main__":
    main()
