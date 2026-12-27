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
st.set_option("client.toolbarMode","minimal")
font=st.sidebar.select_slider("Schriftgröße",options=[16,18,20,23],value=18,format_func=lambda n:{16:"Klein",18:"Normal",20:"Groß",23:"Sehr groß"}[n])
st.markdown(f"""<style>
html {{font-size:{font}px !important;}}
.stApp {{font-family: -apple-system,BlinkMacSystemFont,Arial,sans-serif;}}
.stApp p,.stApp label,.stApp input {{font-size:{font}px !important;}}
.stApp h2 {{font-size:{font+8}px !important;}}
[data-testid="stDeployButton"],#MainMenu,footer,[data-testid="stDecoration"] {{display:none !important;}}
[data-testid="stFileUploader"] section {{padding:1rem;}}
</style>""",unsafe_allow_html=True)
LABELS={"drop":"Entfernen","keep":"Beibehalten","mask":"Maskieren","token":"Pseudonymisieren","bucket":"Gruppieren","prefix":"Generalisieren","year":"Jahr extrahieren","replace":"Ersetzen","redact":"Bereinigen"}
CLASSES={"sensitive":"Sensibel","identifier":"Identifikator","quasi":"Indirekter Identifikator","numeric":"Numerisch","unknown":"Unbekannt"}
REVERSE={v:k for k,v in LABELS.items()}
st.title("DataShield")
st.caption("Datenschutz-Arbeitsbereich · Lokale Verarbeitung · Version 0.3")
st.warning("Verwendung ausdrücklich auf eigene Gefahr. Keine DSGVO-Zertifizierung oder Garantie vollständiger Erkennung.")
with st.sidebar:
    st.header("Projekt")
    mode=st.radio("Profil",["analytics","ki"],format_func=lambda x:"Datenanalyse" if x=="analytics" else "KI-Datenschutz")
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
    st.caption("Ohne konfigurierten Schlüssel gelten Pseudonyme nur innerhalb dieser Sitzung.")
    if st.button("Sitzung leeren"):
        st.session_state.clear(); st.rerun()
st.header("1 · Dateneingang")
a,b,c=st.columns(3)
fmt=a.selectbox("Eingabeformat",FORMATS)
encoding=b.selectbox("Zeichensatz",["utf-8-sig","cp1252","latin1"])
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
    st.error("Import oder Datenanalyse fehlgeschlagen. Format, Größe und Struktur prüfen."); st.stop()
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
bulk_action=st.selectbox("Gemeinsame Maßnahme",ACTIONS,format_func=LABELS.get)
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
table["classification"]=table.source.map(lambda c:CLASSES[info[c]["class"]])
table["action"]=table.action.map(LABELS)
table["hits"]=table.source.map(lambda c:info[c]["hits"])
edited=st.data_editor(table,hide_index=True,use_container_width=True,disabled=["source","classification","hits"],column_order=["include","source","classification","hits","action","target","position","width","prefix"],column_config={
    "include":st.column_config.CheckboxColumn("Ausgabe"),
    "source":"Quellfeld","classification":"Klasse","hits":"Treffer",
    "action":st.column_config.SelectboxColumn("Maßnahme",options=list(LABELS.values()),required=True),
    "target":st.column_config.TextColumn("Ausgabename",required=True),
    "position":st.column_config.NumberColumn("Position",min_value=1,step=1,required=True),
    "width":st.column_config.NumberColumn("Intervall",min_value=1,max_value=100000,step=1,required=True),
    "prefix":st.column_config.NumberColumn("Präfixlänge",min_value=1,max_value=4,step=1,required=True)
},key=statekey+":editor:"+str(st.session_state[revkey]))
edited["action"]=edited.action.map(REVERSE)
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
try:
    # Cache only within this session, so random replacements do not change during review.
    result_key=hashlib.sha256((fingerprint+json.dumps(template,sort_keys=True)+hashlib.sha256(key).hexdigest()).encode()).hexdigest()
    if st.session_state.get("result_key")!=result_key:
        st.session_state["result"]=transform(df,rules,key,domain,int(width),params=params)
        st.session_state["result_key"]=result_key
    out=st.session_state["result"]
    technical=validate(df,out,rules,info,qi,int(k),True,mode)
    st.header("4 · Vorschau und Prüfung")
    st.caption("Die Vorschau ist keine Freigabe. Angezeigte Werte können weiterhin vertraulich sein.")
    left,right=st.columns(2)
    with left:
        st.subheader("Originaldaten")
        show_original=st.checkbox("Originalwerte bewusst anzeigen",key="original:"+result_key)
        original_preview=df.head(10) if show_original else protected_preview(df)
        colors=lambda col: ["background-color: #fee2e2; color:#7f1d1d" if rules[col.name]=="drop" else "" for _ in col]
        st.table(original_preview.style.apply(colors,axis=0))
    with right:
        st.subheader("Transformierte Daten")
        show_output=st.checkbox("Transformierte Werte bewusst anzeigen",key="output:"+result_key)
        arranged=output_layout(out,mapping)
        preview=arranged.head(10) if show_output else protected_preview(arranged)
        reverse_mapping={v:k for k,v in mapping.items()}
        def highlight(col):
            source=reverse_mapping[col.name]
            return ["background-color:#dcfce7;color:#14532d" if rules[source]!="keep" else "" for _ in col]
        st.table(preview.style.apply(highlight,axis=0))
    st.caption("Rot: entfernte Felder · Grün: transformierte Felder · Neutral: unveränderte Felder")
    st.subheader("Prüfergebnis")
    a,b,c,d=st.columns(4)
    a.metric("Datensätze",len(out))
    b.metric("Ausgabefelder",len(out.columns))
    c.metric("Entfernte Felder",len(df.columns)-len(out.columns))
    d.metric("Kleinste Gruppe",technical["min_group"] if technical["min_group"] is not None else "Nicht geprüft")
    if technical["blocks"]:
        for reason in technical["blocks"]: st.error(reason)
    else: st.success("Konfigurierte technische Prüfungen bestanden.")
    for warning in technical["warnings"]: st.warning(warning)
    if technical["utility"]:
        st.subheader("Vergleich der Kennzahlen")
        metrics=pd.DataFrame.from_dict(technical["utility"],orient="index").rename(columns={"sum_before":"Summe vorher","sum_after":"Summe nachher","nulls_before":"Fehlwerte vorher","nulls_after":"Fehlwerte nachher"})
        st.table(metrics)
    st.info(technical["notice"])
    st.header("5 · Exportfreigabe")
    review=st.checkbox("Ich habe Spalten, indirekte Identifikatoren, Empfänger und Restrisiken geprüft.",key="review:"+review_key+":"+result_key)
    report=validate(df,out,rules,info,qi,int(k),review and bool(purpose.strip()),mode)
    if report["blocks"]:
        st.error("Export gesperrt: "+"; ".join(report["blocks"]))
    else:
        st.success("Export nach manueller Prüfung möglich.")
        payload=write(arranged,output,outsep)
        safe="".join(x for x in filename if x.isalnum() or x in "_-")[:80] or "datashield_export"
        st.download_button("Geschützte Daten herunterladen",payload,safe+"."+output)
    german_report={"Status":"Gesperrt" if report["blocks"] else "Manuell geprüft","Sperrgründe":report["blocks"],"Warnungen":report["warnings"],"Datensätze":report["rows"],"Ausgabefelder":report["columns"],"Kleinste Gruppe":report["min_group"],"Kennzahlen":{c:{"Summe vorher":v["sum_before"],"Summe nachher":v["sum_after"],"Fehlwerte vorher":v["nulls_before"],"Fehlwerte nachher":v["nulls_after"]} for c,v in report["utility"].items()},"Hinweis":report["notice"]}
    st.download_button("Prüfbericht herunterladen",json.dumps(german_report,ensure_ascii=False,indent=2),"pruefbericht.json","application/json")
except Exception:
    st.error("Transformation oder Export fehlgeschlagen. Regeln und Datentypen prüfen.")
