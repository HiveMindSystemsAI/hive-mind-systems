"""Grove memory-card schema linter + secret/personal scan. Stdlib only."""
import json, pathlib, re, sys
SECRET=[r"ghp_[A-Za-z0-9]{20,}",r"gho_[A-Za-z0-9]{20,}",r"sk-[A-Za-z0-9]{20,}",r"AKIA[0-9A-Z]{16}",r"-----BEGIN [A-Z ]*PRIVATE KEY-----",r"(?i)(api[_-]?key|password|secret|token)\s*[:=]\s*\S+"]
PERSONAL=[r"[A-Za-z0-9._%+-]+@(gmail|yahoo|outlook|hotmail)\.com",r"\b\d{3}[-. ]\d{3}[-. ]\d{4}\b",r"\b\d{3}-\d{2}-\d{4}\b"]
def lint(root):
    root=pathlib.Path(root); errs=[]
    for d in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("__")):
        cj, rm = d/"card.json", d/"README.md"
        if not cj.exists() or not rm.exists(): errs.append(f"{d.name}: missing card.json/README"); continue
        try: j=json.loads(cj.read_text())
        except Exception as e: errs.append(f"{d.name}: bad json {e}"); continue
        for k in ("card","version","updated","subject","links"):
            if k not in j: errs.append(f"{d.name}: missing {k}")
        if j.get("card")!="grove-memory-card": errs.append(f"{d.name}: card type")
        s=j.get("subject",{})
        for k in ("name","role","work"):
            if not s.get(k): errs.append(f"{d.name}: subject.{k} empty")
        if "universal" not in j.get("links",{}): errs.append(f"{d.name}: links.universal")
        text=cj.read_text()+rm.read_text()
        if "Public-safe" not in rm.read_text(): errs.append(f"{d.name}: no public-safe note")
        for pat in SECRET+PERSONAL:
            if re.search(pat,text): errs.append(f"{d.name}: scan hit {pat[:24]}")
    idx=(root/"README.md")
    if idx.exists():
        for d in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("__")):
            if d.name not in idx.read_text(): errs.append(f"index missing {d.name}")
    return errs
if __name__=="__main__":
    e=lint(sys.argv[1] if len(sys.argv)>1 else ".")
    print("\n".join(e) if e else "ALL CARDS PASS"); sys.exit(1 if e else 0)
