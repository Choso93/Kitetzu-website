#!/usr/bin/env python3
"""Build the supplier package of a style: sewing patterns, tech pack (PDF + XLSX) and a zip.

  build.py <STYLE-ID>                     full build: patterns per size (PDF 1:1 + DXF), tech pack, zip
  build.py <STYLE-ID> --quick             tech pack draft in seconds (measurements from the draft, no pattern files)
  build.py <STYLE-ID> --sizes S,M,L       other sizes than style.pattern.sizes
  build.py <STYLE-ID> --formats a0,a4,dxf other pattern formats (a0, a1, a4, letter, rollNNN, dxf, projector)
  build.py <STYLE-ID> --lang de           tech pack in German (default English for the supplier)
  build.py <STYLE-ID> --final             refuse when open points (TBD) remain – use before sending

Output: design/out/<STYLE-ID>/v<version>/ and design/out/<STYLE-ID>/<STYLE-ID>_v<version>_supplier-package.zip
Exit codes: 0 ok, 2 pattern check failed, 3 --final with open points, 1 other errors.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import time
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

README = """KITETZU – supplier package
Style: {sid} – {name}
Version: {ver} · built {date}

CONTENTS
{files}

NOTES FOR THE FACTORY
- The tech pack (PDF) is the reference. The XLSX holds the same tables for editing; send fit
  comments back in the "Measurements" sheet.
- Patterns: seam allowances are INCLUDED ({sa}). DXF files are 1:1 in mm with AAMA layers
  (one file per size). PDF patterns: print at 100 % / actual size and check the 5 x 5 cm
  control square.
- Measurements are derived from the pattern of the sample size {base}. Please make a proto in
  size {base} first and confirm fit before grading the other sizes.
- Open points are marked TBD in the tech pack. Do not start bulk production while TBD points remain.
- Sewing instructions (if included) are a construction reference only; follow the construction page
  of the tech pack.
{status}
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="KITETZU Supplier-Paket bauen", epilog=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("style")
    ap.add_argument("--sizes")
    ap.add_argument("--formats")
    ap.add_argument("--lang", default="en", choices=["en", "de"])
    ap.add_argument("--pattern-lang", default="en", choices=["en", "de"])
    ap.add_argument("--quick", action="store_true", help="nur Tech-Pack-Entwurf, keine Schnittdateien")
    ap.add_argument("--final", action="store_true", help="abbrechen, wenn noch TBD offen ist")
    ap.add_argument("--no-booklet", action="store_true", help="Nähanleitung nicht ins Paket legen")
    ap.add_argument("--out", help="anderer Ausgabeordner")
    a = ap.parse_args(argv)

    lib = C.Library.load()
    style, path = C.load_style(a.style)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import kdb
    errs = kdb.check_style(style, lib)
    if errs:
        print("❌ Style hat Fehler – erst beheben (kdb.py check " + style["id"] + "):")
        for e in errs:
            print("   - " + e)
        return 1
    internal = ("order.retail_eur", "description_de", "open_questions", "quelle", "name_de")
    open_points = [p for p in C.count_tbd(style) if not p.startswith(internal)]
    for ln in style.get("bom") or []:          # open values in the library items the style uses
        if "material" in ln:
            open_points += [f"material {ln['material']}.{p}" for p in C.count_tbd(lib.materials.get(ln["material"], {}))
                            if not p.startswith("notiz")]
    for cw in style.get("colorways") or []:
        for part, key in (cw.get("parts") or {}).items():
            if not C.is_tbd(key):
                open_points += [f"color {key}.{p}" for p in C.count_tbd(lib.colors.get(key, {}))]
    open_points = list(dict.fromkeys(open_points))
    if a.final and open_points:
        print(f"⛔ --final: {len(open_points)} offene Punkte – nicht versandfertig:")
        for p in open_points:
            print("   - " + p)
        return 3

    import patterns as P
    import techpack as TP
    sid, ver = style["id"], style.get("version", 1)
    sizes = [s.strip() for s in a.sizes.split(",")] if a.sizes else None
    formats = [f.strip() for f in a.formats.split(",")] if a.formats else None
    base_out = a.out or os.path.join(C.OUT, sid)
    out = os.path.join(base_out, f"v{ver}")
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    t0 = time.time()
    print(f"▶ {sid} v{ver} – {style.get('name_de') or style.get('name_en')} ({'Entwurf' if a.quick else 'komplett'})")
    if a.quick:
        pr = P.measure_only(style, lib, sizes, a.pattern_lang)
    else:
        pr = P.build_patterns(style, lib, os.path.join(out, "patterns"), sizes, formats, a.pattern_lang)
    if not pr.ok:
        print("❌ Der Schnitt besteht die Nähbarkeitsprüfung nicht. Ursache im Prüfbericht beheben "
              "(meist widersprüchliche Optionen/Maße):")
        if a.quick:
            bad = [ln for ln in pr.failed_report.splitlines() if "❌" in ln]
            print("\n".join(["| Area | Check | Target | Actual | Δ | Result | Note |"] + bad))
        else:
            print(f"   {pr.failed_report}")
        return 2
    poms = P.pom_table(style, lib, pr)
    flats = P.render_flats(pr.base_pattern, style.get("artwork") or [], os.path.join(out, "techpack", f"{sid}_flats.png"))
    custom = style.get("flats") or {}
    if isinstance(custom, dict) and custom.get("image"):
        fp = os.path.join(os.path.dirname(path), custom["image"])
        if os.path.exists(fp):
            flats = fp

    # package manifest (names relative to the zip root)
    pkg: list[tuple[str, str]] = []
    for label, f in pr.files:
        low = f.lower()
        if low.endswith((".pdf", ".dxf", ".svg")) and "sewing_instructions" not in low and "naehanleitung" not in low:
            pkg.append((f, os.path.join("patterns", os.path.relpath(f, os.path.join(out, "patterns")))))
        elif low.endswith("validation_report.md") or low.endswith("pruefbericht.md"):
            pkg.append((f, os.path.join("patterns", os.path.relpath(f, os.path.join(out, "patterns")))))
        elif ("sewing_instructions.pdf" in low or "naehanleitung.pdf" in low) and not a.no_booklet \
                and not any(z.startswith("construction-reference/") for _, z in pkg):   # one booklet is enough
            pkg.append((f, os.path.join("construction-reference", os.path.basename(os.path.dirname(f)) + "_"
                                        + os.path.basename(f))))
        elif low.endswith("cutting_layout.png") or low.endswith("zuschnittplan.png"):
            pkg.append((f, os.path.join("patterns", os.path.relpath(f, os.path.join(out, "patterns")))))
    for rp in pr.reports:
        if os.path.exists(rp):
            pkg.append((rp, os.path.join("patterns", os.path.relpath(rp, os.path.join(out, "patterns")))))
    for art in style.get("artwork") or []:
        f = art.get("file")
        fp = os.path.join(os.path.dirname(path), f) if f and not C.is_tbd(f) else None
        if fp and os.path.exists(fp):
            pkg.append((fp, os.path.join("artwork", os.path.basename(fp))))
    code2size = {lib.size_info(s).get("generator"): s for s in pr.sizes}
    renamed = []
    for src, arc in pkg:                       # DXF per size: generator code (m50) → KITETZU size (M)
        for code, size in code2size.items():
            arc = arc.replace(f"_{code}_aama.dxf", f"_{size}_aama.dxf")
        renamed.append((src, arc))
    pkg = list(dict((z, (s, z)) for s, z in renamed).values())
    pdf_name, xlsx_name = f"{sid}_v{ver}_techpack.pdf", f"{sid}_v{ver}_techpack.xlsx"
    names = [pdf_name, xlsx_name] + sorted(z for _, z in pkg)

    pdf = TP.build_pdf(style, lib, pr, poms, flats, os.path.join(out, "techpack", pdf_name), names, a.lang, open_points)
    xlsx = TP.build_xlsx(style, lib, pr, poms, os.path.join(out, "techpack", xlsx_name))
    zip_path = os.path.join(base_out, f"{sid}_v{ver}_supplier-package{'-DRAFT' if (open_points or a.quick) else ''}.zip")
    for old in os.listdir(base_out):
        if old.startswith(f"{sid}_v{ver}_supplier-package") and old.endswith(".zip"):
            os.remove(os.path.join(base_out, old))
    status = ("\nSTATUS: DRAFT – open points:\n" + "\n".join(f"  - {p}" for p in open_points)) if open_points else \
        "\nSTATUS: complete (no open points)"
    if a.quick:
        status += "\nQUICK BUILD: no pattern files – measurements from the pattern draft only."
    readme = README.format(sid=sid, name=style.get("name_en", ""), ver=ver, date=C.today(),
                           files="\n".join(f"- {n}" for n in names), sa=pr.seam_allowance or "see tech pack",
                           base=(style.get("pattern") or {}).get("base_size"), status=status)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(pdf, pdf_name)
        z.write(xlsx, xlsx_name)
        for src, arc in pkg:
            z.write(src, arc)
        z.writestr("README.txt", readme)

    rel = lambda p: os.path.relpath(p, C.ROOT)  # noqa: E731
    print(f"\n✅ Fertig in {time.time() - t0:.0f} s")
    print(f"   Tech Pack PDF:  {rel(pdf)}")
    print(f"   Tech Pack XLSX: {rel(xlsx)}")
    print(f"   Zeichnung:      {rel(flats) if flats else '–'}")
    print(f"   Paket (zip):    {rel(zip_path)}  ({len(names) + 1} Dateien)")
    if not a.quick:
        print(f"   Schnitte:       {rel(os.path.join(out, 'patterns'))}/  (Prüfberichte: validation_report.md)")
    print(f"\nMaßtabelle ({', '.join(pr.sizes)}):")
    for r in poms:
        print(f"   {r['code']:>2} {r['name']:<30} " + "  ".join(f"{s}:{C.fmt(r['values'].get(s))}" for s in pr.sizes))
    if open_points:
        print(f"\n⚠️ {len(open_points)} offene Punkte (im Tech Pack rot als TBD):")
        for p in open_points:
            print("   - " + p)
    if pr.warnings:
        import re
        grouped: dict[str, list[str]] = {}
        for w in pr.warnings:          # "S: Arm length …" for several sizes → one line
            size, _, msg = w.partition(": ")
            grouped.setdefault(re.sub(r"\d+(\.\d+)? cm", "… cm", msg), []).append(size)
        print("\nHinweise des Schnitt-Generators (keine Fehler):")
        for msg, szs in grouped.items():
            print(f"   - {msg} ({', '.join(dict.fromkeys(szs))})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
