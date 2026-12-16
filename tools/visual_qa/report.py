"""Offline side-by-side HTML report; render evidence, not an aesthetic score."""
import argparse
from html import escape
import json
import re
from pathlib import Path

from PIL import Image

if __package__:
    from .contract import CASES, HEADINGS, BASES, case_key, case_base_count
else:
    from contract import CASES, HEADINGS, BASES, case_key, case_base_count


def read(root, version):
    path = root / version / "report.json"
    if not path.is_file():
        return {"errors": ["Missing report"], "cases": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"errors": [str(exc)], "cases": []}


def validate(root, version, report, expected_sha=None):
    """Fail closed for missing, duplicated, corrupt or mislabeled evidence."""
    errors = []
    prefix = version + ": "
    sha = report.get("sha", "")
    if not re.fullmatch(r"[0-9a-f]{40}", sha) or (expected_sha and sha != expected_sha):
        errors.append(prefix + "Invalid checkout SHA")
    if report.get("errors"):
        errors.append(prefix + "Capture reported global errors")
    expected = {case_key(case, width, theme, sidebar): (case, width, height, theme, sidebar)
                for case, width, height, theme, sidebar in CASES}
    rows = report.get("cases", [])
    keys = [c["case"] for c in rows]
    if len(keys) != len(set(keys)) or set(keys) != set(expected):
        errors.append(prefix + "Missing, duplicate or unknown cases")
    for row in rows:
        key = row["case"]
        if key not in expected:
            continue
        case, width, height, theme, sidebar = expected[key]
        label = prefix + key + ": "
        if (row.get("viewport") != [width, height] or row.get("theme") != theme
                or row.get("sidebar") != sidebar or row.get("errors")):
            errors.append(label + "Invalid scenario metadata or browser errors")
        if set(row.get("sections", {})) != set(HEADINGS) or any(
                not isinstance(v, (int, float)) or v <= 0 for v in row.get("sections", {}).values()):
            errors.append(label + "Missing or invalid section geometry")
        count = case_base_count(case)
        if [c.get("base") for c in row.get("cards", [])] != list(BASES[:count]):
            errors.append(label + "Missing or misordered city cards")
        if set(row.get("expected_fields", {})) != set(BASES[:count]):
            errors.append(label + "Missing projection evidence")
        matrix = row.get("matrix")
        if matrix is not None:
            access = matrix.get("access", {})
            if (matrix.get("bases") != list(BASES[:count])
                    or matrix.get("verified_fields") != {"housing": "housing_range", "subtotal": "subtotal",
                                                         "near": "near", "returns": "returns", "overnight": "overnight"}
                    or matrix.get("default_collapsed") is not True
                    or matrix.get("details_verified_and_closed") is not True
                    or access.get("last_visible") is not True
                    or not row.get("expanded_geometry")):
                errors.append(label + "Incomplete matrix or disclosure evidence")
        if case == "rail" and not row.get("rail_highlights"):
            errors.append(label + "Missing direction-specific rail evidence")
        contrast = row.get("contrast", {})
        if not isinstance(contrast.get("measured"), int) or contrast.get("measured", 0) <= 0:
            errors.append(label + "Missing measured text contrast")
        if set(row.get("section_framing", {})) != set(HEADINGS):
            errors.append(label + "Missing screenshot framing evidence")
        if any(v["heading_y"] < v["header_bottom"] - 2 for v in row.get("section_framing", {}).values()):
            errors.append(label + "Section heading occluded")
        # Existing low-contrast baseline is evidence, not a capture failure.
        # The candidate must resolve the summary/heading contrast problems.
        if version == "candidate":
            critical = [issue for issue in contrast.get("issues", []) if issue["scope"] in {"summary","heading","control"}]
            if critical:
                errors.append(label + "Text contrast below WCAG AA: " + str(critical[:5]))
        images = row.get("images", [])
        if len(images) != len(set(images)):
            errors.append(label + "Duplicate image references")
        for index in range(1, len(HEADINGS) + 1):
            tiles = sorted(p for p in images if re.fullmatch(
                rf"{re.escape(key)}/{index:02d}-[0-9]{{2}}\.png", p))
            if not tiles or tiles != [f"{key}/{index:02d}-{n:02d}.png"
                                     for n in range(1, len(tiles) + 1)]:
                errors.append(label + f"Missing or noncontiguous images for section {index}")
        for name in images:
            if not re.fullmatch(rf"{re.escape(key)}/[0-9]{{2}}-[0-9]{{2}}\.png", name):
                errors.append(label + "Invalid screenshot path")
                continue
            try:
                with Image.open(root / version / name) as im:
                    if im.format != "PNG" or im.size != (width, height):
                        raise ValueError("Wrong screenshot format or dimensions")
                    im.verify()
            except (OSError, ValueError, SyntaxError) as exc:
                errors.append(label + name + ": " + str(exc))
    return errors


def render(root, baseline_sha=None, candidate_sha=None):
    reports = {v: read(root, v) for v in ("baseline", "candidate")}
    cases = {v: {c["case"]: c for c in r["cases"]} for v, r in reports.items()}
    failures = validate(root, "baseline", reports["baseline"], baseline_sha)
    failures += validate(root, "candidate", reports["candidate"], candidate_sha)
    for key in set(cases["baseline"]) & set(cases["candidate"]):
        if cases["baseline"][key].get("fonts") != cases["candidate"][key].get("fonts"):
            failures.append(key + ": Different loaded font faces between versions")
    parts = ['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>QA01 — Comparação visual</title>',
             '<style>body{font:16px system-ui;margin:24px;color:#163a4d;background:#f8f6f1}section{margin:24px 0}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.panel{background:white;padding:12px;min-width:0;border:1px solid #ddd}img{max-width:100%;height:auto}pre{white-space:pre-wrap;overflow-wrap:anywhere}a{color:inherit} @media(max-width:700px){.grid{grid-template-columns:1fr}}</style>',
             '<h1>QA01 — Comparação visual</h1><p>Fixture sintética, renderer real da comparação. Capturas por seção no viewport real, com sobreposição quando necessário. Não representa aceite estético nem valida autenticação ou persistência.</p>']
    if failures:
        parts.append("<h2>Falhas de integridade</h2><pre>" + escape("\n".join(failures)) + "</pre>")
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
                    parts.append("<pre>" + escape(json.dumps({k: row.get(k) for k in ("errors", "warnings", "sections", "geometry", "expanded_geometry", "matrix", "cards", "fonts", "sidebar_width", "rail_highlights", "contrast", "section_framing", "header_overlap_px")}, ensure_ascii=False, indent=2)) + "</pre>")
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
    for key, candidate in cases["candidate"].items():
        baseline = cases["baseline"].get(key, {})
        new = set(candidate.get("warnings", [])) - set(baseline.get("warnings", []))
        if new:
            failures.append(f"{key}: {', '.join(sorted(new))}")
    print("Visual evidence failures:", failures)
    return int(bool(failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--baseline-sha")
    parser.add_argument("--candidate-sha")
    args = parser.parse_args()
    raise SystemExit(render(args.root, args.baseline_sha, args.candidate_sha))
