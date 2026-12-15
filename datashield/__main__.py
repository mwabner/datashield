import argparse,json,os,secrets
from pathlib import Path
from .connectors import read,write,FORMATS
from .engine import profile,transform,validate

def main():
    p=argparse.ArgumentParser()
    p.add_argument("input",type=Path);p.add_argument("--output",type=Path)
    p.add_argument("--policy",type=Path);p.add_argument("--mode",choices=["analytics","ki"],default="analytics")
    p.add_argument("--delimiter",default=";");p.add_argument("--encoding",default="utf-8-sig")
    p.add_argument("--domain",default="demo");p.add_argument("--k",type=int,default=5)
    p.add_argument("--reviewed",action="store_true");p.add_argument("--purpose",default="")
    a=p.parse_args()
    try:
        df=read(a.input.read_bytes(),a.input.suffix[1:].lower(),a.encoding,a.delimiter)
        info=profile(df,a.mode)
        if not a.output:
            print(json.dumps(info,ensure_ascii=False));return 0
        if a.output.resolve()==a.input.resolve() or a.output.exists(): raise ValueError()
        rules=json.loads(a.policy.read_text())["rules"] if a.policy else {c:v["action"] for c,v in info.items()}
        key=bytes.fromhex(os.environ["DATASHIELD_KEY_HEX"]) if "DATASHIELD_KEY_HEX" in os.environ else secrets.token_bytes(32)
        out=transform(df,rules,key,a.domain)
        qi=[c for c in out if info[c]["class"]=="quasi"]
        report=validate(df,out,rules,info,qi,a.k,a.reviewed and bool(a.purpose.strip()),a.mode)
        print(json.dumps(report,ensure_ascii=False))
        if report["blocks"]: return 2
        payload=write(out,a.output.suffix[1:].lower(),a.delimiter)
        import tempfile
        with tempfile.NamedTemporaryFile(dir=a.output.parent,delete=False) as tmp:
            name=tmp.name
            try:
                tmp.write(payload);tmp.flush();os.fsync(tmp.fileno())
                os.link(name,a.output)
            finally: os.unlink(name)
        return 0
    except Exception:
        print("Verarbeitung fehlgeschlagen; Eingaben prüfen.");return 1
if __name__=="__main__": raise SystemExit(main())
