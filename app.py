import json
import os
import secrets
import hashlib
import streamlit as st
from datashield.connectors import read,write,FORMATS
from datashield.engine import profile,transform,validate,ACTIONS

st.set_page_config(page_title="DataShield",page_icon="🛡️",layout="wide")
st.title("DataShield")
st.caption("Privacy workspace · Lokale Verarbeitung · Prototyp 0.1")
st.warning("Nur künstliche Testdaten verwenden. Keine DSGVO-Zertifizierung oder Garantie vollständiger Erkennung.")
with st.sidebar:
    st.header("Projekt")
    mode=st.radio("Profil",["analytics","ki"],format_func=lambda x:"Analytics" if x=="analytics" else "KI Privacy")
    domain=st.text_input("Projektdomäne","demo")
    k=st.number_input("Mindestgruppengröße k",min_value=2,max_value=100,value=5)
    width=st.number_input("Numerische Intervallbreite",min_value=1,value=10)
    if "key" not in st.session_state: st.session_state.key=secrets.token_bytes(32)
    keyhex=os.getenv("DATASHIELD_KEY_HEX")
    try:
        key=bytes.fromhex(keyhex) if keyhex else st.session_state.key
        if len(key)<32: raise ValueError()
    except ValueError:
        st.error("Ungültiger Schlüssel"); st.stop()
    st.caption("Ohne konfigurierten Schlüssel gelten Tokens nur innerhalb dieser Sitzung.")
    if st.button("Sitzung leeren"):
        st.session_state.clear(); st.rerun()
st.header("1 · Dateneingang")
a,b,c=st.columns(3)
fmt=a.selectbox("Eingabeformat",FORMATS)
encoding=b.selectbox("Encoding",["utf-8-sig","cp1252","latin1"])
delimiter=c.selectbox("CSV-Trennzeichen",[";",",","|","\t"])
sheet=st.number_input("Excel-Blattindex (0 = erstes)",min_value=0,value=0) if fmt=="xlsx" else 0
upload=st.file_uploader("Datei auswählen",type=[fmt])
demo=st.checkbox("Fiktive Beispieldaten verwenden")
if demo:
    raw=("customer_id;name;email;age;revenue\n"+"\n".join(f"{i};Test Person {i};demo{i}@example.invalid;{50+i%5};{100+i}" for i in range(1,11))).encode()
    fmt="csv";delimiter=";";encoding="utf-8-sig"
elif upload: raw=upload.getvalue()
else: st.stop()
try:
    df=read(raw,fmt,encoding,delimiter,int(sheet))
    info=profile(df,mode)
except Exception:
    st.error("Import oder Profiling fehlgeschlagen. Format, Größe und Struktur prüfen."); st.stop()
fingerprint=hashlib.sha256(raw+repr((fmt,encoding,delimiter,sheet,mode)).encode()).hexdigest()
st.metric("Datensätze",len(df));st.header("2 · Spalten und Regeln")
st.caption("Keine Rohwertvorschau. Regeln prüfen und bei Bedarf anpassen.")
policy=st.file_uploader("Optional: gespeichertes Regelprofil (JSON)",type=["json"],key="policy")
loaded={}
if policy:
    try:
        obj=json.loads(policy.getvalue())
        if obj["version"]!=1 or set(obj["rules"])!=set(df.columns) or not all(x in ACTIONS for x in obj["rules"].values()): raise ValueError()
        loaded=obj["rules"]
    except Exception: st.error("Regelprofil passt nicht zur Datei.");st.stop()
policyhash=hashlib.sha256(json.dumps(loaded,sort_keys=True).encode()).hexdigest()
rules={}
for i,(c,p) in enumerate(info.items()):
    x,y,z=st.columns([3,3,3])
    x.write(c);y.caption(f"{p['class']} · {p['hits']} Treffer · {p['distinct']} verschiedene Werte")
    rules[c]=z.selectbox("Maßnahme",ACTIONS,index=ACTIONS.index(loaded.get(c,p["action"])),key=f"{fingerprint}:{policyhash}:{i}",label_visibility="collapsed")
st.download_button("Regelprofil speichern",json.dumps({"version":1,"rules":rules},ensure_ascii=False,indent=2),"policy.json","application/json")
remaining=[c for c in rules if rules[c]!="drop"]
qi=st.multiselect("Indirekte Identifikatoren für Gruppenprüfung",remaining,default=[c for c in remaining if info[c]["class"]=="quasi"],key=f"qi:{fingerprint}:{hashlib.sha256(repr(rules).encode()).hexdigest()}")
st.header("3 · Datenausgang")
a,b,c=st.columns(3)
output=a.selectbox("Ausgabeformat",FORMATS)
outsep=b.selectbox("Ausgabe-Trennzeichen",[";",",","|","\t"])
filename=c.text_input("Ausgabedateiname","datashield_export")
purpose=st.text_input("Verwendungszweck (wird nicht gespeichert)")
review=st.checkbox("Ich habe Spalten, indirekte Identifikatoren, Empfänger und Restrisiken geprüft.")
try:
    out=transform(df,rules,key,domain,int(width))
    report=validate(df,out,rules,info,qi,int(k),review and bool(purpose.strip()),mode)
    st.header("4 · Prüfung")
    if report["blocks"]: st.error("Export blockiert: "+"; ".join(report["blocks"]))
    else: st.success("Manuell geprüfter Export möglich – keine Anonymitätsgarantie.")
    st.json(report)
    if not report["blocks"]:
        payload=write(out,output,outsep)
        safe="".join(x for x in filename if x.isalnum() or x in "_-")[:80] or "datashield_export"
        st.download_button("Geschützte Daten herunterladen",payload,safe+"."+output)
    st.download_button("Prüfbericht herunterladen",json.dumps(report,ensure_ascii=False,indent=2),"report.json","application/json")
except Exception:
    st.error("Transformation oder Export fehlgeschlagen. Regeln und Datentypen prüfen.")
