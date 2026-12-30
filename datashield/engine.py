import hashlib
import hmac
import re
import math
import pandas as pd
from faker import Faker

PATTERNS = {
 "email": r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
 "iban": r"(?i)\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]){11,30}\b",
 "phone": r"(?<!\w)(?:\+\d{1,3}|0)[\d ()/-]{7,}\d(?!\w)",
 "ip": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
 "secret": r"(?i)(?:api[_ -]?key|password|token|passwort)\s*[:=]\s*\S+|\bsk-[A-Za-z0-9_-]{12,}",
 "card": r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)",
}
DIRECT = re.compile(r"(?i)(name|e.?mail|telefon|phone|adresse|address|street|straße|strasse|iban|konto|password|passwort|secret|token|api.?key|diagnos|patient|gehalt|salary|steuer|ausweis|credit.?card|kreditkarte|notiz|note|comment|freitext|hostname|domain|firma|company|lieferant)")
QI = re.compile(r"(?i)(^age$|alter|birth|geburt|plz|postal|zip|gender|geschlecht|beruf|occupation|region|stadt|city|datum|date)")
ID = re.compile(r"(?i)(^id$|[_ -]id$|nummer$|number$)")
ACTIONS=("drop","keep","mask","token","bucket","prefix","year","replace","redact")
def hits(v):
    return [k for k,p in PATTERNS.items() if re.search(p,str(v))]
def profile(df, mode="analytics"):
    result={}
    for c in df:
        s=df[c].dropna()
        count=sum(bool(hits(v)) for v in s)
        if DIRECT.search(c) or count:
            cls,action="sensitive","drop"
        elif ID.search(c):
            cls,action="identifier","token" if mode=="analytics" else "drop"
        elif QI.search(c):
            cls,action="quasi","drop"
            if mode=="analytics":
                if re.search(r"(?i)(^age$|alter)",c): action="bucket"
                elif re.search(r"(?i)(plz|postal|zip)",c): action="prefix"
                elif re.search(r"(?i)(date|datum|birth|geburt)",c): action="year"
        elif pd.api.types.is_numeric_dtype(s) or (len(s) and pd.to_numeric(s,errors="coerce").notna().all()):
            cls,action="numeric","keep" if mode=="analytics" else "drop"
        else:
            cls,action="unknown","drop"
        result[c]={"class":cls,"action":action,"hits":count,"nulls":int(df[c].isna().sum()),"distinct":int(s.nunique())}
    return result

def token(v,key,domain):
    if len(key)<32: raise ValueError("Schlüssel zu kurz")
    msg=domain.encode()+b"\x00"+str(v).encode()
    return "DS_"+hmac.new(key,msg,hashlib.sha256).hexdigest()

def transform(df,rules,key,domain="default",width=10,params=None):
    if set(rules)!=set(df.columns) or width<1 or not domain:
        raise ValueError("Ungültige Regeln")
    out=pd.DataFrame(index=df.index)
    fake=Faker("de_DE")
    for c,action in rules.items():
        if action not in ACTIONS: raise ValueError("Unbekannte Aktion")
        if action=="drop": continue
        p=(params or {}).get(c,{})
        w=int(p.get("width",width)); prefix=int(p.get("prefix",3))
        if w<1 or not 1<=prefix<=4: raise ValueError("Ungültige Parameter")
        def convert(v):
            if pd.isna(v): return None
            if action=="keep": return v
            if action=="mask": return "[MASKIERT]"
            if action=="token": return token(v,key,domain+":"+c)
            if action=="bucket":
                n=math.floor(float(v)/w)*w
                return f"{n}–{n+w-1}"
            if action=="prefix": return str(v)[:prefix]+"x"*(len(str(v))-prefix) if len(str(v))>prefix else "[MASKIERT]"
            if action=="year": return str(pd.to_datetime(v,errors="raise").year)
            if action=="replace": return fake.name()
            if action=="redact":
                s=str(v)
                for p in PATTERNS.values(): s=re.sub(p,"[MASKIERT]",s)
                return s
        out[c]=df[c].map(convert)
    if not len(out.columns): raise ValueError("Keine Ausgabespalten")
    return out

def validate(original,out,rules,classification,qi,k=5,reviewed=False,mode="analytics"):
    blocks=[]; warnings=[]; field_blocks={}
    def block(reason,*fields):
        blocks.append(reason)
        for f in fields:
            if reason not in field_blocks.setdefault(f,[]): field_blocks[f].append(reason)
    for c in out:
        action=rules[c]; cls=classification[c]["class"]
        if hits(c) or any(hits(v) for v in out[c].dropna() if not (action=="token" and str(v).startswith("DS_"))):
            block("Verbleibendes Erkennungsmuster",c)
        if cls=="sensitive" and action in ("keep","redact","prefix","year","bucket"):
            block("Sensible Spalte nicht ausreichend geschützt",c)
        if mode=="ki" and action in ("token","replace","redact"):
            block("KI-Profil erlaubt diese Transformation nicht",c)
        if cls=="unknown" and action=="keep":
            block("Unklassifizierte Spalte beibehalten",c)
        if cls=="identifier" and action=="keep":
            block("Identifikator beibehalten",c)
        if cls=="quasi" and action=="keep":
            block("Indirekter Identifikator unverändert",c)
    required=[c for c in out if classification[c]["class"]=="quasi" and rules[c]!="mask"]
    if not set(required).issubset(qi): block("QI-Auswahl unvollständig",*[c for c in required if c not in qi])
    if not set(qi).issubset(out.columns): block("QI nicht in Ausgabe",*[c for c in qi if c not in out.columns])
    min_group=None
    if qi and set(qi).issubset(out.columns):
        sizes=out.groupby(qi,dropna=False).size()
        min_group=int(sizes.min())
        if min_group<k: block("Mindestgruppengröße unterschritten",*qi)
    else: warnings.append("Keine QI-Gruppenprüfung möglich")
    utility={}
    for c in out:
        if rules[c]=="keep":
            a=pd.to_numeric(original[c],errors="coerce"); b=pd.to_numeric(out[c],errors="coerce")
            if a.notna().any() and math.isfinite(a.sum()) and math.isfinite(b.sum()):
                utility[c]={"sum_before":float(a.sum()),"sum_after":float(b.sum()),"nulls_before":int(a.isna().sum()),"nulls_after":int(b.isna().sum())}
    if not reviewed: blocks.append("Manuelle Zweck- und Restrisikoprüfung fehlt")
    return {"status":"blocked" if blocks else "reviewed_export","blocks":sorted(set(blocks)),"field_blocks":field_blocks,"warnings":warnings,"rows":len(out),"columns":len(out.columns),"min_group":min_group,"utility":utility,"notice":"Keine nachgewiesene Anonymität; Mustererkennung ist unvollständig. Pseudonyme können personenbezogen bleiben."}
