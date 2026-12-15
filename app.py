import json
import os
import secrets
import hashlib
import streamlit as st
import pandas as pd
from datashield.layout import compile_layout,output_layout,protected_preview
from datashield.connectors import read,write,FORMATS
from datashield.engine import profile,transform,validate,ACTIONS

st.set_page_config(page_title="DataShield",page_icon="🛡️",layout="wide")
st.title("DataShield")
st.caption("Privacy workspace · Lokale Verarbeitung · Prototyp 0.2")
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
st.caption("Felder auswählen, Regeln ändern, Ausgabenamen und Reihenfolge festlegen.")
policy=st.file_uploader("Transformationsvorlage laden (JSON)",type=["json"],key="policy")
try:
    loaded=json.loads(policy.getvalue()) if policy else {}
    if loaded and loaded.get("version") not in (1,2): raise ValueError()
    defaults=[dict(source=c,include=p["action"]!="drop",action=p["action"],target=c,position=i+1,width=int(width),prefix=3) for i,(c,p) in enumerate(info.items())]
    if loaded.get("version")==1:
        if set(loaded["rules"])!=set(df.columns): raise ValueError()
        for r in defaults:
            r["action"]=loaded["rules"][r["source"]];r["include"]=r["action"]!="drop"
    elif loaded.get("version")==2:
        defaults=loaded["fields"]
        compile_layout(defaults,df.columns)
except Exception:
    st.error("Vorlage ungültig oder nicht zum Schema passend.");st.stop()
policyhash=hashlib.sha256(json.dumps(loaded,sort_keys=True).encode()).hexdigest()
statekey="layout:"+fingerprint+":"+policyhash
if statekey not in st.session_state: st.session_state[statekey]=defaults
revkey=statekey+":rev"
if revkey not in st.session_state: st.session_state[revkey]=0
bulk=st.multiselect("Felder gemeinsam bearbeiten",list(df.columns))
bulk_action=st.selectbox("Gemeinsame Maßnahme",ACTIONS)
a,b,c=st.columns(3)
if a.button("Maßnahme anwenden"):
    for r in st.session_state[statekey]:
        if r["source"] in bulk: r.update(action=bulk_action,include=bulk_action!="drop")
    st.session_state[revkey]+=1
if b.button("Alle auswählen"):
    for r in st.session_state[statekey]:
        r["include"]=True
        if r["action"]=="drop": r["action"]="keep"
    st.session_state[revkey]+=1
if c.button("Vorschläge zurücksetzen"):
    st.session_state[statekey]=defaults
    st.session_state[revkey]+=1
table=pd.DataFrame(st.session_state[statekey])
table["classification"]=table.source.map(lambda c:info[c]["class"])
table["hits"]=table.source.map(lambda c:info[c]["hits"])
edited=st.data_editor(table,hide_index=True,use_container_width=True,disabled=["source","classification","hits"],column_order=["include","source","classification","hits","action","target","position","width","prefix"],column_config={
    "include":st.column_config.CheckboxColumn("Ausgabe"),
    "source":"Quellfeld","classification":"Klasse","hits":"Treffer",
    "action":st.column_config.SelectboxColumn("Maßnahme",options=list(ACTIONS),required=True),
    "target":st.column_config.TextColumn("Ausgabename",required=True),
    "position":st.column_config.NumberColumn("Position",min_value=1,step=1,required=True),
    "width":st.column_config.NumberColumn("Intervall",min_value=1,max_value=100000,step=1,required=True),
    "prefix":st.column_config.NumberColumn("Präfixlänge",min_value=1,max_value=4,step=1,required=True)
},key=statekey+":editor:"+str(st.session_state[revkey]))
rows=edited.drop(columns=["classification","hits"]).to_dict("records")
st.session_state[statekey]=rows
try:
    rules,params,mapping=compile_layout(rows,df.columns)
except Exception:
    st.error("Mindestens ein Ausgabefeld und eindeutige gültige Ausgabenamen erforderlich.");st.stop()
remaining=list(mapping)
qi=st.multiselect("Indirekte Identifikatoren für Gruppenprüfung",remaining,default=[c for c in remaining if info[c]["class"]=="quasi"],key="qi:"+statekey+":"+hashlib.sha256(repr(remaining).encode()).hexdigest())
st.header("3 · Datenausgang")
a,b,c=st.columns(3)
output=a.selectbox("Ausgabeformat",FORMATS)
outsep=b.selectbox("Ausgabe-Trennzeichen",[";",",","|","\t"])
filename=c.text_input("Ausgabedateiname","datashield_export")
purpose=st.text_input("Verwendungszweck (wird nicht gespeichert)")
template={"version":2,"fields":rows,"mode":mode,"domain":domain,"k":int(k),"qi":qi,"output":output,"delimiter":outsep,"filename":filename}
st.download_button("Transformationsvorlage speichern",json.dumps(template,ensure_ascii=False,indent=2),"policy.json","application/json")
review_key=hashlib.sha256((fingerprint+json.dumps(template,sort_keys=True)+purpose).encode()).hexdigest()
review=st.checkbox("Ich habe Spalten, indirekte Identifikatoren, Empfänger und Restrisiken geprüft.",key="review:"+review_key)
try:
    out=transform(df,rules,key,domain,int(width),params=params)
    report=validate(df,out,rules,info,qi,int(k),review and bool(purpose.strip()),mode)
    st.header("4 · Vorschau und Prüfung")
    left,right=st.columns(2)
    left.caption("Original · Werte geschützt")
    left.dataframe(protected_preview(df),use_container_width=True)
    right.caption("Ausgabe · Werte geschützt bis zur Freigabe")
    right.dataframe(protected_preview(output_layout(out,mapping)) if report["blocks"] else output_layout(out,mapping).head(10),use_container_width=True)
    if report["blocks"]: st.error("Export blockiert: "+"; ".join(report["blocks"]))
    else: st.success("Manuell geprüfter Export möglich – keine Anonymitätsgarantie.")
    st.json(report)
    if not report["blocks"]:
        payload=write(output_layout(out,mapping),output,outsep)
        safe="".join(x for x in filename if x.isalnum() or x in "_-")[:80] or "datashield_export"
        st.download_button("Geschützte Daten herunterladen",payload,safe+"."+output)
    st.download_button("Prüfbericht herunterladen",json.dumps(report,ensure_ascii=False,indent=2),"report.json","application/json")
except Exception:
    st.error("Transformation oder Export fehlgeschlagen. Regeln und Datentypen prüfen.")
