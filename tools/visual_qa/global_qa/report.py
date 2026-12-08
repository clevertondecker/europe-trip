"""Offline evidence gallery; missing or corrupt screenshots fail closed."""
import argparse
from html import escape
import json
from pathlib import Path
import re
from PIL import Image
from .scenarios import SCENARIOS, PROFILES, select_scenarios

def validate(root, manifest):
    errors=list(manifest.get("errors",[]))
    rows=manifest.get("cases",[])
    profile=manifest.get("profile")
    area=manifest.get("area")
    requested=manifest.get("requested_scenarios")
    try:
        expected=[s.id for s in select_scenarios(profile,area,requested,priority_only=manifest.get("priority_only",False))]
    except ValueError as exc:
        expected=[]
        errors.append(str(exc))
    if not expected or manifest.get("expected")!=expected or [r.get("id") for r in rows]!=expected:
        errors.append("Missing, duplicated or unexpected scenarios")
    if not re.fullmatch(r"[a-f0-9]{40}",manifest.get("sha","")):
        errors.append("Invalid SHA")
    for row in rows:
        ident=row["id"]
        if row.get("errors"): errors.append(ident+": capture failed")
        if profile not in PROFILES or row.get("viewport")!=list(PROFILES[profile][:2]):
            errors.append(ident+": invalid viewport")
        if not row.get("diagnostics",{}).get("surfaces"):
            errors.append(ident+": missing rendered palette")
        if not row.get("diagnostics",{}).get("ux"):
            errors.append(ident+": missing UX geometry evidence")
        if not row.get("contrast",{}).get("measured"):
            errors.append(ident+": missing text contrast evidence")
        scenario=next((s for s in SCENARIOS if s.id==ident),None)
        if scenario is None or row.get("fixture")!=scenario.fixture or row.get("navigation_steps")!=[list(step) for step in scenario.steps]:
            errors.append(ident+": scenario fixture or navigation mismatch")
        tiles=row.get("tiles",[])
        if not tiles or tiles[0]["top"]!=0 or tiles[-1]["top"]+tiles[-1]["height"]<tiles[-1]["total"]-2:
            errors.append(ident+": incomplete scroll evidence")
        if len(tiles)!=len(row.get("images",[])):
            errors.append(ident+": tile/image mismatch")
        images=row.get("images",[])
        if not images or images!=[f"screens/{ident}/{n:03d}.png" for n in range(1,len(images)+1)]:
            errors.append(ident+": invalid image sequence")
            continue
        for name in images:
            try:
                with Image.open(root/name) as im:
                    if im.format!="PNG" or im.size!=tuple(row["viewport"]): raise ValueError("Invalid image dimensions or format")
                    im.verify()
            except (OSError,ValueError,SyntaxError) as exc:
                errors.append(ident+": "+str(exc))
    return errors

def render(root):
    manifest=json.loads((root/"manifest.json").read_text(encoding="utf-8"))
    errors=validate(root,manifest)
    rows=manifest.get("cases",[])
    summary={"sha":manifest.get("sha"),"profile":manifest.get("profile"),
             "area":manifest.get("area"),"priority_only":manifest.get("priority_only",False),
             "scenarios":len(rows),"screenshots":sum(len(r["images"]) for r in rows),
             "contrast_findings":sum(len(r.get("contrast",{}).get("issues",[])) for r in rows),
             "failures":errors,"seconds":round(sum(r.get("seconds",0) for r in rows),2)}
    (root/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    parts=['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>QA02A — Auditoria visual</title>',
           '<style>body{font:16px system-ui;max-width:1300px;margin:24px auto;padding:12px;background:#f6f9fc;color:#163a4d}img{max-width:100%;height:auto;border:1px solid #cedce6}pre{white-space:pre-wrap;overflow-wrap:anywhere}section{margin:32px 0}a{color:inherit}</style>',
           '<h1>QA02A — Capturas da aplicação real</h1><pre>'+escape(json.dumps(summary,ensure_ascii=False,indent=2))+'</pre>',
           '<p>Referência cromática desejada: Cobertura dos dados. Cores computadas, não aprovação estética.</p>',
           '<pre>'+escape(json.dumps(manifest.get("limitations"),ensure_ascii=False,indent=2))+'</pre>']
    for row in rows:
        parts.append('<p><a href="#'+escape(row["id"],quote=True)+'">'+escape(row["area"]+" / "+row["task"]+" "+row["subtab"])+'</a></p>')
    for row in rows:
        parts.append('<section id="'+escape(row["id"],quote=True)+'"><h2>'+escape(row["area"]+" / "+row["task"]+" "+row["subtab"])+'</h2>')
        parts.append('<details><summary>Diagnóstico e paleta</summary><pre>'+escape(json.dumps({k:v for k,v in row.items() if k!="images"},ensure_ascii=False,indent=2))+'</pre></details>')
        for name in row["images"]:
            href=escape(name,quote=True)
            parts.append('<a href="'+href+'"><img loading="lazy" src="'+href+'" alt="'+href+'"></a>')
        parts.append('</section>')
    (root/"index.html").write_text("\n".join(parts)+"</html>",encoding="utf-8")
    print(summary)
    return int(bool(errors))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    raise SystemExit(render(parser.parse_args().root))
