"""Offline evidence gallery; missing or corrupt screenshots fail closed."""
import argparse
from html import escape
import json
from pathlib import Path
import re
from PIL import Image
from .scenarios import SCENARIOS, PROFILES, select_scenarios

def validate_tiles(tiles, header_overlap):
    """A first/last screenshot is insufficient; require continuous coverage."""
    if (not tiles or type(header_overlap) not in (int,float)
            or header_overlap<0 or tiles[0].get("top")!=0):
        return False
    try:
        for i,tile in enumerate(tiles):
            top,height,total=(tile[k] for k in ("top","height","total"))
            if not all(type(v) in (int,float) for v in (top,height,total)):
                return False
            if top<0 or height<=header_overlap or total<height or top+height>total+2:
                return False
            if i:
                prev=tiles[i-1]
                if top<=prev["top"] or top+header_overlap>prev["top"]+prev["height"]+2:
                    return False
        return tiles[-1]["top"]+tiles[-1]["height"]>=tiles[-1]["total"]-2
    except (KeyError,TypeError):
        return False

def validate(root, manifest, *, expected_sha=None, expected_profile=None, expected_area=None):
    errors=list(manifest.get("errors",[]))
    rows=manifest.get("cases",[])
    profile=manifest.get("profile")
    area=manifest.get("area")
    requested=manifest.get("requested_scenarios")
    for key,expected_value in (("sha",expected_sha),("profile",expected_profile),("area",expected_area)):
        if expected_value is not None and manifest.get(key)!=expected_value:
            errors.append("Unexpected manifest "+key)
    try:
        expected=[s.id for s in select_scenarios(profile,area,requested,priority_only=manifest.get("priority_only",False))]
    except ValueError as exc:
        expected=[]
        errors.append(str(exc))
    if not expected or manifest.get("expected")!=expected or [r.get("id") for r in rows]!=expected:
        errors.append("Missing, duplicated or unexpected scenarios")
    if not re.fullmatch(r"[a-f0-9]{40}",manifest.get("sha","")):
        errors.append("Invalid SHA")
    if manifest.get("readability_contract")==1 and profile=="desktop" and area in ("all","Planejar"):
        proof=manifest.get("readability_self_test",{})
        negative={x.get("kind") for x in proof.get("negative",{}).get("issues",[])}
        positive=proof.get("positive",{})
        if not {"split-number","clipped-text","split-word","main-overflow"}<=negative or positive.get("measured")!=3 or positive.get("issues")!=[]:
            errors.append("Missing or failed QA-B1 browser controls")
    for row in rows:
        ident=row["id"]
        if row.get("errors"): errors.append(ident+": capture failed")
        if profile not in PROFILES or row.get("viewport")!=list(PROFILES[profile][:2]):
            errors.append(ident+": invalid viewport")
        if not row.get("diagnostics",{}).get("surfaces"):
            errors.append(ident+": missing rendered palette")
        if not row.get("diagnostics",{}).get("ux"):
            errors.append(ident+": missing UX geometry evidence")
        if manifest.get("readability_contract")==1:
            readability=row.get("diagnostics",{}).get("readability",{})
            if type(readability.get("measured")) is not int or readability.get("measured",0)<1 or not isinstance(readability.get("issues"),list):
                errors.append(ident+": missing QA-B1 readability evidence")
            elif ident in {"comparison-logistics","comparison-dense-logistics","comparison-dense-two","comparison-dense-three"} and profile=="mobile" and any(
                    issue.get("kind")=="main-overflow" for issue in readability["issues"]):
                errors.append(ident+": C04 global overflow regression")
        if not row.get("contrast",{}).get("measured"):
            errors.append(ident+": missing text contrast evidence")
        scenario=next((s for s in SCENARIOS if s.id==ident),None)
        if scenario is None or any(row.get(key)!=getattr(scenario,key) for key in ("area","task","subtab","fixture","base_count")) or row.get("navigation_steps")!=[list(step) for step in scenario.steps]:
            errors.append(ident+": scenario fixture or navigation mismatch")
        tiles=row.get("tiles",[])
        if row.get("profile")!=profile or (profile in PROFILES and row.get("theme")!=PROFILES[profile][2]):
            errors.append(ident+": profile or theme mismatch")
        if not validate_tiles(tiles,row.get("header_overlap")):
            errors.append(ident+": incomplete scroll evidence")
        if len(tiles)!=len(row.get("images",[])):
            errors.append(ident+": tile/image mismatch")
        images=row.get("images",[])
        if not images or images!=[f"screens/{ident}/{n:03d}.png" for n in range(1,len(images)+1)]:
            errors.append(ident+": invalid image sequence")
            continue
        extra=row.get("ux141_evidence",{})
        if ident in {"simulations-custom","simulations-handoffs"} and manifest.get("readability_contract")==1:
            expected_extra={label:f"screens/{ident}/ux141-{label}.png" for label in ("collapsed","expanded","sources")}
            if extra!=expected_extra:
                errors.append(ident+": missing UX141 disclosure evidence")
        ux142=row.get("ux142_evidence",{})
        if ident=="simulations-handoffs" and manifest.get("readability_contract")==1:
            expected={label:f"screens/{ident}/ux142-{label}.png" for label in
                      ("stay-collapsed","stay-expanded","general-collapsed","general-expanded")}
            if ux142!=expected:
                errors.append(ident+": missing UX142 disclosure evidence")
        ux143=row.get("ux143_evidence",{})
        if ident in {"simulations-custom","simulations-handoffs"} and manifest.get("readability_contract")==1:
            expected={"lodging-comparison":f"screens/{ident}/ux143-lodging-comparison.png"}
            if ux143!=expected:
                errors.append(ident+": missing UX143 lodging comparison evidence")
        ux144=row.get("ux144_evidence",{})
        if ident=="simulations-handoffs" and manifest.get("readability_contract")==1:
            expected={label:f"screens/{ident}/ux144-{label}.png" for label in ("food-expanded","food-evidence")}
            if ux144!=expected:
                errors.append(ident+": missing UX144 food disclosure evidence")
        for name in images+list(extra.values())+list(ux142.values())+list(ux143.values())+list(ux144.values()):
            try:
                with Image.open(root/name) as im:
                    if im.format!="PNG" or im.size!=tuple(row["viewport"]): raise ValueError("Invalid image dimensions or format")
                    im.verify()
                with Image.open(root/name) as im:
                    im.load()
            except (OSError,ValueError,SyntaxError) as exc:
                errors.append(ident+": "+str(exc))
    return errors

def render(root, **expected):
    manifest=json.loads((root/"manifest.json").read_text(encoding="utf-8"))
    errors=validate(root,manifest,**expected)
    rows=manifest.get("cases",[])
    summary={"sha":manifest.get("sha"),"profile":manifest.get("profile"),
             "area":manifest.get("area"),"priority_only":manifest.get("priority_only",False),
             "scenarios":len(rows),"screenshots":sum(len(r["images"]) for r in rows),
             "contrast_findings":sum(len(r.get("contrast",{}).get("issues",[])) for r in rows),
             "readability_findings":sum(len(r.get("diagnostics",{}).get("readability",{}).get("issues",[])) for r in rows),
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
        for name in row["images"]+list(row.get("ux141_evidence",{}).values())+list(row.get("ux142_evidence",{}).values())+list(row.get("ux143_evidence",{}).values())+list(row.get("ux144_evidence",{}).values()):
            href=escape(name,quote=True)
            parts.append('<a href="'+href+'"><img loading="lazy" src="'+href+'" alt="'+href+'"></a>')
        parts.append('</section>')
    (root/"index.html").write_text("\n".join(parts)+"</html>",encoding="utf-8")
    print(summary)
    return int(bool(errors))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("--expected-sha")
    parser.add_argument("--expected-profile")
    parser.add_argument("--expected-area")
    args=parser.parse_args()
    raise SystemExit(render(args.root,expected_sha=args.expected_sha,expected_profile=args.expected_profile,expected_area=args.expected_area))
