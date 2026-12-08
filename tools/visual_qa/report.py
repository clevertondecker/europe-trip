"""Offline side-by-side HTML report; render evidence, not an aesthetic score."""
import argparse
from html import escape
import json
from pathlib import Path


def read(root, version):
    path = root / version / "report.json"
    if not path.is_file():
        return {"errors": ["Missing report"], "cases": []}
    return json.loads(path.read_text(encoding="utf-8"))


def render(root):
    reports = {v: read(root, v) for v in ("baseline", "candidate")}
    cases = {v: {c["case"]: c for c in r["cases"]} for v, r in reports.items()}
    parts = ['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>QA01 — Comparação visual</title>',
             '<style>body{font:16px system-ui;margin:24px;color:#163a4d;background:#f8f6f1}section{margin:24px 0}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.panel{background:white;padding:12px;min-width:0;border:1px solid #ddd}img{max-width:100%;height:auto}pre{white-space:pre-wrap;overflow-wrap:anywhere}a{color:inherit} @media(max-width:700px){.grid{grid-template-columns:1fr}}</style>',
             '<h1>QA01 — Comparação visual</h1><p>Fixture sintética, renderer real da comparação. Capturas por seção no viewport real, com sobreposição quando necessário. Não representa aceite estético nem valida autenticação ou persistência.</p>']
    for version, report in reports.items():
        parts.append(f'<p><b>{version}</b>: {escape(str(report.get("sha", "indisponível")))} · {escape(str(report.get("dependencies", {})))} · Chromium {escape(str(report.get("browser", "?")))}</p>')
        if report.get("errors"):
            parts.append("<pre>" + escape(str(report["errors"])) + "</pre>")
    for key in sorted(set(cases["baseline"]) | set(cases["candidate"])):
        parts.append(f"<section><h2>{escape(key)}</h2>")
        for section in range(1, 5):
            parts.append('<div class="grid">')
            for version in ("baseline", "candidate"):
                row = cases[version].get(key, {})
                parts.append(f'<div class="panel"><h3>{version} · seção {section}</h3>')
                if section == 1:
                    parts.append("<pre>" + escape(json.dumps({k: row.get(k) for k in ("errors", "warnings", "sections", "geometry", "cards")}, ensure_ascii=False, indent=2)) + "</pre>")
                for image in row.get("images", []):
                    if Path(image).name.startswith(f"{section:02d}-") or (section == 1 and image.endswith("failure.png")):
                        src = escape(version + "/" + image, quote=True)
                        parts.append(f'<a href="{src}"><img src="{src}" loading="lazy" alt="{src}"></a>')
                parts.append("</div>")
            parts.append("</div>")
        parts.append("</section>")
    (root / "index.html").write_text("\n".join(parts) + "</html>", encoding="utf-8")
    # Report overflow separately from screenshot integrity. Fail on newly
    # introduced candidate warnings, not known baseline limitations.
    failures = []
    for key, candidate in cases["candidate"].items():
        baseline = cases["baseline"].get(key, {})
        new = set(candidate.get("warnings", [])) - set(baseline.get("warnings", []))
        if new:
            failures.append(f"{key}: {', '.join(sorted(new))}")
    print("New overflow warnings:", failures)
    return int(bool(failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    raise SystemExit(render(parser.parse_args().root))
