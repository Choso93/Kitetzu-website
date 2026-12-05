"""Tech pack for the supplier: PDF (A4 landscape) and XLSX, from a style spec plus the pattern results."""
from __future__ import annotations

import html
import os
import re

import common as C

RED = "#e63322"
INK = "#141416"
GREY = "#6b6b73"
LIGHT = "#f4f4f5"
LINE = "#d4d4d8"

T = {
    "en": dict(style="Style", collection="Collection", version="Version", status="Status", date="Date",
               supplier="Supplier", block="Base block", fit="Fit", main="Main fabric", sizes="Size range",
               base="Sample size", colorways="Colourways", qty="Order quantity", draft="DRAFT – {n} open point(s), "
               "marked TBD in red. Not for bulk production.", final="RELEASED FOR SAMPLING", cover="Overview",
               poms="Measurement chart (finished garment, cm)", bom="Bill of materials", constr="Construction",
               art="Artwork & placement", labels="Labels, packaging & order", code="POM", desc="Description",
               how="How to measure", tol="Tol ±", item="Item", spec="Specification", place="Placement",
               cons="Qty / consumption", pieces="Pattern pieces", piece="Piece", cut="Cut", fabric="Fabric",
               op="Operation", stitch="Stitch (ISO 4915)", notes="Notes", sa="Seam allowance", spi="Stitch density",
               pnotes="Pattern notes", technique="Technique", zone="Zone", size_cm="Size (cm)", colors="Colours",
               file="File", noart="No artwork on this style.", care="Care instructions", origin="Country of origin",
               folding="Folding", order="Order", total="Total", fob="Target FOB (EUR)", exf="Ex-factory",
               files="Files in this package", rev="Revisions", appr="Approval", designer="KITETZU design",
               sup_sig="Supplier", sign="Name / date / signature", grade="Values from the pattern, rounded to 0.5 cm. "
               "Verify on the proto sample and return fit comments with this chart.",
               flats_note="Technical flats drawn from the pattern (sample size). Red numbers = artwork positions.",
               confidential="Confidential – property of KITETZU", page="Page", type="Type", m_fabric="Fabric",
               m_trim="Trim", size_split="Size split", desc_en="Description"),
    "de": dict(style="Style", collection="Kollektion", version="Version", status="Status", date="Datum",
               supplier="Lieferant", block="Grundschnitt", fit="Passform", main="Oberstoff", sizes="Größen",
               base="Mustergröße", colorways="Farbvarianten", qty="Bestellmenge", draft="ENTWURF – {n} offene(r) Punkt(e), "
               "rot als TBD markiert. Nicht für die Serienproduktion.", final="FREIGEGEBEN FÜR MUSTER", cover="Übersicht",
               poms="Maßtabelle (Fertigmaße, cm)", bom="Materialliste", constr="Verarbeitung",
               art="Artwork & Platzierung", labels="Etiketten, Verpackung & Bestellung", code="Maß",
               desc="Bezeichnung", how="Messanleitung", tol="Tol ±", item="Artikel", spec="Spezifikation",
               place="Platzierung", cons="Menge / Verbrauch", pieces="Schnittteile", piece="Teil", cut="Zuschnitt",
               fabric="Stoff", op="Arbeitsgang", stitch="Stich (ISO 4915)", notes="Hinweise", sa="Nahtzugabe",
               spi="Stichdichte", pnotes="Hinweise aus dem Schnitt", technique="Technik", zone="Zone",
               size_cm="Größe (cm)", colors="Farben", file="Datei", noart="Kein Artwork an diesem Style.",
               care="Pflegehinweise", origin="Herkunftsland", folding="Faltung", order="Bestellung", total="Gesamt",
               fob="Ziel-FOB (EUR)", exf="Ex-Factory", files="Dateien im Paket", rev="Revisionen", appr="Freigabe",
               designer="KITETZU Design", sup_sig="Lieferant", sign="Name / Datum / Unterschrift",
               grade="Werte aus dem Schnitt, auf 0,5 cm gerundet. Am Proto prüfen und Passformkommentare mit dieser "
               "Tabelle zurückschicken.", flats_note="Technische Zeichnung aus dem Schnitt (Mustergröße). Rote Nummern = "
               "Artwork-Positionen.", confidential="Vertraulich – Eigentum von KITETZU", page="Seite", type="Art",
               m_fabric="Stoff", m_trim="Zutat", size_split="Größenaufteilung", desc_en="Beschreibung"),
}

CJK_CANDIDATES = [
    "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/Library/Fonts/Arial Unicode.ttf", "C:/Windows/Fonts/msgothic.ttc", "C:/Windows/Fonts/YuGothM.ttc",
]
_CJK_RE = re.compile(r"[\u3000-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]+")
_FONTS: dict = {}


def _fonts():
    if _FONTS:
        return _FONTS
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    fdir = os.path.join(os.path.dirname(C.GENERATOR_DIR), "assets", "fonts")
    pdfmetrics.registerFont(TTFont("KBody", os.path.join(fdir, "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("KBold", os.path.join(fdir, "DejaVuSans-Bold.ttf")))
    from reportlab.lib.fonts import addMapping
    addMapping("KBody", 0, 0, "KBody")
    addMapping("KBody", 1, 0, "KBold")
    addMapping("KBody", 0, 1, "KBody")
    addMapping("KBody", 1, 1, "KBold")
    _FONTS["cjk"] = None
    for p in CJK_CANDIDATES:
        if os.path.exists(p):
            try:
                pdfmetrics.registerFont(TTFont("KCJK", p, subfontIndex=0) if p.endswith(".ttc") else TTFont("KCJK", p))
                _FONTS["cjk"] = "KCJK"
                break
            except Exception:   # pragma: no cover - try the next font
                continue
    _FONTS["ok"] = True
    return _FONTS


def esc(v) -> str:
    """Escaped paragraph text: TBD in red, CJK runs in a CJK font (or spelled out when there is none)."""
    s = C.fmt(v)
    out = html.escape(s)
    cjk = _fonts().get("cjk")
    out = _CJK_RE.sub((lambda m: f'<font name="{cjk}">{m.group(0)}</font>') if cjk else (lambda m: "[kanji]"), out)
    if C.is_tbd(v) or "TBD" in s:
        out = re.sub(r"TBD", f'<font color="{RED}"><b>TBD</b></font>', out)
    return out


# ---------------------------------------------------------------- data shaping (shared by PDF and XLSX)

def colorway_cells(line: dict, style: dict, lib: C.Library) -> list[str]:
    part = line.get("color_part")
    out = []
    for cw in style.get("colorways") or []:
        if not part:
            out.append("–")
            continue
        key = (cw.get("parts") or {}).get(part)
        c = lib.color(key)
        out.append("TBD" if C.is_tbd(key) else f"{c.get('name')} ({c.get('code')}), Pantone {C.fmt(c.get('pantone'))}")
    return out


def bom_rows(style: dict, lib: C.Library, pr) -> list[dict]:
    base = (style.get("pattern") or {}).get("base_size")
    need = (pr.fabric_need.get(base) if pr else None) or {}
    rows = []
    fabric_seen = 0
    for i, line in enumerate(style.get("bom") or [], 1):
        if "material" in line:
            m = lib.materials.get(line["material"], {})
            group = "Rib knit" if m.get("generator_fabric") == "rib" else ("Main fabric" if fabric_seen == 0 else None)
            fabric_seen += 1
            n = need.get(group) if group else None
            width = m.get("width_cm")
            if isinstance(n, (int, float)):
                cons = f"≈ {n / 1000:.2f} m @ {C.fmt(width)} cm (size {base})"
            elif pr is not None and not pr.fabric_need:
                cons = line.get("qty") or "– (full build: build.py without --quick)"
            else:
                cons = C.fmt(line.get("qty", "TBD"))
            spec = ", ".join(x for x in (C.fmt(m.get("composition")), f"{C.fmt(m.get('weight_gsm'))} gsm",
                                         C.fmt(m.get("finish"), "")) if x)
            rows.append(dict(no=i, type="fabric", key=line["material"], item=m.get("name", line["material"]), spec=spec,
                             placement=line.get("placement", ""), cons=cons,
                             colors=colorway_cells(line, style, lib), status=m.get("status", "")))
        else:
            t = lib.trims.get(line.get("trim", ""), {})
            rows.append(dict(no=i, type="trim", key=line.get("trim"), item=t.get("name", line.get("trim")),
                             spec=t.get("spec", ""), placement=line.get("placement", ""), cons=C.fmt(line.get("qty", "")),
                             colors=colorway_cells(line, style, lib), status=t.get("status", "")))
    return rows


def construction_rows(style: dict, lib: C.Library) -> list[dict]:
    block = lib.blocks[style["block"]]
    rows = []
    for i, op in enumerate(list(block.get("construction") or []) + list(style.get("construction_extra") or []), 1):
        code = str(op.get("stitch", ""))
        rows.append(dict(no=i, op=op.get("operation", ""), stitch=f"{code} {lib.stitch_name(code)}".strip(),
                         notes=op.get("note", "")))
    return rows


def order_rows(style: dict) -> tuple[list[str], list[list]]:
    sizes = list((style.get("pattern") or {}).get("sizes") or [])
    ss = (style.get("order") or {}).get("size_split")
    head = ["Colourway"] + sizes + ["Total"]
    rows = []
    if isinstance(ss, dict):
        cw_codes = [str(c.get("code")) for c in style.get("colorways") or []]
        if any(str(k) in cw_codes for k in ss):            # per colourway: {ONX: {S: 10, …}, …}
            for code, split in ss.items():
                vals = [(split or {}).get(s, 0) for s in sizes]
                rows.append([code] + vals + [sum(v for v in vals if isinstance(v, (int, float)))])
        else:                                              # one split for all colourways
            vals = [ss.get(s, 0) for s in sizes]
            rows.append(["all"] + vals + [sum(v for v in vals if isinstance(v, (int, float)))])
    return head, rows


# ---------------------------------------------------------------- PDF

def build_pdf(style: dict, lib: C.Library, pr, poms: list[dict], flats_png: str | None, out_pdf: str,
              package_files: list[str], lang: str = "en", open_points: list[str] | None = None) -> str:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                    TableStyle)
    _fonts()
    t = T.get(lang, T["en"])
    W, H = landscape(A4)
    margin = 14 * mm
    usable = W - 2 * margin
    sty = dict(
        h1=ParagraphStyle("h1", fontName="KBold", fontSize=20, leading=24, textColor=colors.HexColor(INK)),
        h2=ParagraphStyle("h2", fontName="KBold", fontSize=13, leading=17, textColor=colors.HexColor(INK), spaceAfter=6),
        p=ParagraphStyle("p", fontName="KBody", fontSize=8.5, leading=11, alignment=TA_LEFT),
        small=ParagraphStyle("s", fontName="KBody", fontSize=7.2, leading=9, textColor=colors.HexColor(GREY)),
        cell=ParagraphStyle("c", fontName="KBody", fontSize=7.6, leading=9.4),
        cellb=ParagraphStyle("cb", fontName="KBold", fontSize=7.6, leading=9.4),
        head=ParagraphStyle("hd", fontName="KBold", fontSize=7.6, leading=9.4, textColor=colors.white),
        banner=ParagraphStyle("b", fontName="KBold", fontSize=9.5, leading=12, textColor=colors.white),
    )
    sid, ver = style["id"], style.get("version", 1)
    date = C.today()

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor(INK))
        canvas.rect(0, H - 12 * mm, W, 12 * mm, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("KBold", 12)
        canvas.drawString(margin, H - 8 * mm, "KITETZU")
        canvas.setFont("KBody", 8.5)
        canvas.drawString(margin + 62, H - 8 * mm, f"TECH PACK · {sid} · {style.get('name_en', '')}")
        canvas.drawRightString(W - margin, H - 8 * mm, f"v{ver} · {date}")
        canvas.setFillColor(colors.HexColor(RED))
        canvas.rect(0, H - 12.8 * mm, W, 0.8 * mm, fill=1, stroke=0)
        canvas.setFillColor(colors.HexColor(GREY))
        canvas.setFont("KBody", 7)
        canvas.drawString(margin, 7 * mm, t["confidential"])
        canvas.drawRightString(W - margin, 7 * mm, f"{t['page']} {doc.page}")
        canvas.restoreState()

    def table(data, widths, header=True, zebra=True, extra=None):
        rows = [[c if not isinstance(c, str) else Paragraph(c, sty["cell"]) for c in r] for r in data]
        if header:
            rows[0] = [Paragraph(str(c), sty["head"]) if isinstance(c, str) else c for c in data[0]]
        tb = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
        cmds = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(LINE)), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
        if header:
            cmds.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(INK)))
        if zebra:
            for i in range(1 if header else 0, len(rows)):
                if i % 2 == 0:
                    cmds.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor(LIGHT)))
        tb.setStyle(TableStyle(cmds + (extra or [])))
        return tb

    def section(title):
        return Paragraph(esc(title), sty["h2"])

    story = []
    n_open = len(open_points or [])
    banner_text = t["draft"].replace("{n}", str(n_open)) if n_open else t["final"]
    banner = Table([[Paragraph(html.escape(banner_text), sty["banner"])]], colWidths=[usable])
    banner.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(RED if n_open else "#2e7d32")),
                                ("LEFTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 4),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))

    # ---- page 1: cover
    block = lib.blocks[style["block"]]
    main = next((r for r in bom_rows(style, lib, pr) if r["type"] == "fabric"), None)
    order = style.get("order") or {}
    info = [
        [t["style"], f"<b>{esc(sid)}</b>"], ["Name", esc(style.get("name_en"))],
        [t["collection"], esc(style.get("collection"))], [t["status"], esc(style.get("status"))],
        [t["version"], esc(ver)], [t["block"], esc(block.get("name"))],
        [t["fit"], esc(block["generator"].get("fit"))], [t["main"], esc(f"{main['item']} – {main['spec']}" if main else "TBD")],
        [t["sizes"], esc((style.get("pattern") or {}).get("sizes"))], [t["base"], esc((style.get("pattern") or {}).get("base_size"))],
        [t["colorways"], esc(", ".join(f"{c.get('name')} ({c.get('code')})" for c in style.get("colorways") or []))],
        [t["qty"], esc(order.get("quantity_total"))], [t["supplier"], esc(order.get("supplier"))],
        [t["exf"], esc(order.get("ex_factory"))],
    ]
    info_tb = table([[Paragraph(f"<b>{esc(k)}</b>", sty["cell"]), Paragraph(v, sty["cell"])] for k, v in info],
                    [32 * mm, 78 * mm], header=False)
    left = []
    if flats_png and os.path.exists(flats_png):
        from PIL import Image as PILImage
        iw, ih = PILImage.open(flats_png).size
        w = usable - 116 * mm
        left.append(Image(flats_png, width=w, height=w * ih / iw))
        left.append(Paragraph(esc(t["flats_note"]), sty["small"]))
    desc = Paragraph(f"<b>{esc(t['desc_en'])}:</b> {esc(' '.join(str(style.get('description_en', '')).split()))}", sty["p"])
    cover = Table([[left or Paragraph("–", sty["p"]), [info_tb, Spacer(1, 6), desc]]],
                  colWidths=[usable - 112 * mm, 112 * mm])
    cover.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story += [Paragraph(f"{esc(style.get('name_en'))}", sty["h1"]), Spacer(1, 4), banner, Spacer(1, 8), cover]
    sw = []
    for cw in style.get("colorways") or []:
        cells = []
        for part, key in (cw.get("parts") or {}).items():
            c = lib.color(key)
            cells.append(f"{part}: {c.get('name')} {C.fmt(c.get('hex'))}")
        sw.append([Paragraph(f"<b>{esc(cw.get('name'))} ({esc(cw.get('code'))})</b>", sty["cell"]),
                   Paragraph(esc(" · ".join(cells)), sty["cell"])])
    if sw:
        story += [Spacer(1, 6), table([[t["colorways"], t["colors"]]] + sw, [50 * mm, usable - 50 * mm])]
    if n_open:
        story += [Spacer(1, 6), Paragraph("<b>Open points:</b> " + esc("; ".join(open_points[:25]))
                                          + (" …" if n_open > 25 else ""), sty["small"])]
    story.append(PageBreak())

    # ---- page 2: measurement chart
    story.append(section(t["poms"]))
    sizes = list(pr.sizes) if pr else list((style.get("pattern") or {}).get("sizes") or [])
    base = (style.get("pattern") or {}).get("base_size")
    head = [t["code"], t["desc"], t["how"], t["tol"]] + sizes
    data = [head]
    for r in poms:
        data.append([f"<b>{esc(r['code'])}</b>", esc(r["name"]), esc(r["how"]), esc(r["tol"])] +
                    [esc(r["values"].get(s)) for s in sizes])
    fixed = 12 * mm + 42 * mm + 14 * mm
    sw_ = max(14 * mm, min(22 * mm, (usable - fixed - 70 * mm) / max(1, len(sizes))))
    widths = [12 * mm, 42 * mm, usable - fixed - sw_ * len(sizes), 14 * mm] + [sw_] * len(sizes)
    extra = []
    if base in sizes:
        bi = 4 + sizes.index(base)
        extra = [("BACKGROUND", (bi, 1), (bi, -1), colors.HexColor("#fde7e4")),
                 ("FONTNAME", (bi, 1), (bi, -1), "KBold")]
    codes = ", ".join(f"{s} = {lib.size_info(s).get('generator')}" for s in sizes if lib.size_info(s).get("generator"))
    story += [table(data, widths, extra=extra) if poms else Paragraph("TBD", sty["p"]), Spacer(1, 4),
              Paragraph(esc(t["grade"]) + (f" {t['base']}: <b>{esc(base)}</b>." if base else ""), sty["small"]),
              Paragraph(esc(("Size codes on the pattern pieces: " if lang == "en" else "Größencodes auf den Schnittteilen: ")
                            + codes), sty["small"]),
              PageBreak()]

    # ---- page 3: BOM
    story.append(section(t["bom"]))
    cws = [f"{c.get('name')} ({c.get('code')})" for c in style.get("colorways") or []]
    head = ["#", t["type"], t["item"], t["spec"], t["place"], t["cons"]] + cws
    cw_w = max(26 * mm, min(40 * mm, (usable - 190 * mm) / max(1, len(cws))))
    widths = [7 * mm, 13 * mm, 36 * mm, usable - 7 * mm - 13 * mm - 36 * mm - 40 * mm - 34 * mm - cw_w * len(cws),
              40 * mm, 34 * mm] + [cw_w] * len(cws)
    data = [head]
    for r in bom_rows(style, lib, pr):
        data.append([esc(r["no"]), esc(t["m_fabric"] if r["type"] == "fabric" else t["m_trim"]),
                     f"<b>{esc(r['item'])}</b>", esc(r["spec"]), esc(r["placement"]), esc(r["cons"])] +
                    [esc(x) for x in r["colors"]])
    story += [table(data, widths), PageBreak()]

    # ---- page 4: construction
    story.append(section(t["constr"]))
    stitch_kind = "knit" if (main and "knit" in str(lib.materials.get(main["key"], {}).get("type"))) else "woven"
    spi = (lib.stitches.get("spi_default") or {}).get(stitch_kind, "")
    story.append(Paragraph(f"<b>{esc(t['sa'])}:</b> {esc(pr.seam_allowance if pr else 'TBD')} · "
                           f"<b>{esc(t['spi'])}:</b> {esc(spi)}", sty["p"]))
    story.append(Spacer(1, 4))
    data = [["#", t["op"], t["stitch"], t["notes"]]]
    for r in construction_rows(style, lib):
        data.append([esc(r["no"]), f"<b>{esc(r['op'])}</b>", esc(r["stitch"]), esc(r["notes"])])
    story.append(table(data, [8 * mm, 62 * mm, 52 * mm, usable - 122 * mm]))
    if pr and pr.pieces:
        story += [Spacer(1, 8), section(t["pieces"])]
        data = [[t["piece"], t["cut"], t["fabric"]]] + [[esc(p["name"]), esc(f"{p['cut']}×" + (" (pair)" if p.get("mirror") else "")),
                                                          esc(p["fabric"])] for p in pr.pieces]
        story.append(table(data, [70 * mm, 30 * mm, 50 * mm]))
    if pr and pr.notes:
        story += [Spacer(1, 6), Paragraph(f"<b>{esc(t['pnotes'])}:</b> " + esc(" · ".join(pr.notes)), sty["small"])]
    story.append(PageBreak())

    # ---- page 5: artwork
    story.append(section(t["art"]))
    arts = style.get("artwork") or []
    if flats_png and os.path.exists(flats_png) and arts:
        from PIL import Image as PILImage
        iw, ih = PILImage.open(flats_png).size
        w = usable * 0.62
        story.append(Image(flats_png, width=w, height=w * ih / iw))
    if arts:
        data = [["#", "Name", t["technique"], t["zone"], t["size_cm"], t["colors"], t["file"], t["notes"]]]
        for a_ in arts:
            img = None
            f = a_.get("file")
            fp = os.path.join(C.DESIGN, "styles", style["id"], f) if f and not C.is_tbd(f) else None
            if fp and os.path.exists(fp) and fp.lower().endswith((".png", ".jpg", ".jpeg")):
                from PIL import Image as PILImage
                iw, ih = PILImage.open(fp).size
                img = Image(fp, width=24 * mm, height=24 * mm * ih / iw)
            off = a_.get("offset_cm")
            zone = C.fmt(a_.get("zone")) + (f" ({C.fmt(off)})" if off else "")
            data.append([f"<b>{esc(a_.get('id'))}</b>", esc(a_.get("name")), esc(a_.get("technique")), esc(zone),
                         esc(a_.get("size_cm")), esc([lib.color(c).get("name") for c in a_.get("colors") or []]),
                         img or esc(f), esc(a_.get("notes"))])
        story.append(table(data, [9 * mm, 34 * mm, 34 * mm, 34 * mm, 18 * mm, 30 * mm, 28 * mm, usable - 187 * mm]))
    else:
        story.append(Paragraph(esc(t["noart"]), sty["p"]))
    story.append(PageBreak())

    # ---- page 6: labels, packaging, order, files, approval
    story.append(section(t["labels"]))
    lp = style.get("labels_packaging") or {}
    lab = [[t["item"], t["spec"], t["place"]]]
    for r in bom_rows(style, lib, pr):
        tr = lib.trims.get(r["key"] or "", {})
        if r["type"] == "trim" and tr.get("category") in ("label", "packaging"):
            lab.append([f"<b>{esc(r['item'])}</b>", esc(r["spec"]), esc(r["placement"])])
    lab += [[f"<b>{esc(t['care'])}</b>", esc(lp.get("care_instructions")), ""],
            [f"<b>{esc(t['origin'])}</b>", esc(lp.get("country_of_origin")), ""],
            [f"<b>{esc(t['folding'])}</b>", esc(lp.get("folding")), ""]]
    story.append(table(lab, [55 * mm, usable - 115 * mm, 60 * mm]))
    story += [Spacer(1, 8), section(t["order"])]
    head, rows = order_rows(style)
    o = [[f"<b>{esc(t['qty'])}</b>", esc(order.get("quantity_total")), f"<b>{esc(t['fob'])}</b>", esc(order.get("target_fob_eur"))],
         [f"<b>{esc(t['exf'])}</b>", esc(order.get("ex_factory")), f"<b>{esc(t['supplier'])}</b>", esc(order.get("supplier"))]]
    story.append(table(o, [40 * mm, 60 * mm, 40 * mm, 60 * mm], header=False, zebra=False))
    if rows:
        story += [Spacer(1, 4), table([head] + [[esc(x) for x in r] for r in rows], [30 * mm] + [16 * mm] * (len(head) - 1))]
    else:
        story += [Spacer(1, 4), Paragraph(f"<b>{esc(t['size_split'])}:</b> {esc(order.get('size_split'))}", sty["p"])]
    if package_files:
        story += [Spacer(1, 8), section(t["files"]), Paragraph(esc(" · ".join(package_files)), sty["small"])]
    revs = style.get("revisions") or []
    if revs:
        story += [Spacer(1, 8), section(t["rev"]),
                  table([["v", t["date"], t["notes"]]] + [[esc(r.get("version")), esc(r.get("date")), esc(r.get("note"))]
                                                          for r in revs], [12 * mm, 28 * mm, usable - 40 * mm])]
    sig = Table([[Paragraph(f"<b>{esc(t['designer'])}</b><br/>{esc(t['sign'])}", sty["cell"]),
                  Paragraph(f"<b>{esc(t['sup_sig'])}</b><br/>{esc(t['sign'])}", sty["cell"])]],
                colWidths=[usable / 2] * 2, rowHeights=[22 * mm])
    sig.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor(INK)), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story += [Spacer(1, 10), KeepTogether([section(t["appr"]), sig])]

    os.makedirs(os.path.dirname(out_pdf), exist_ok=True)
    doc = SimpleDocTemplate(out_pdf, pagesize=landscape(A4), leftMargin=margin, rightMargin=margin,
                            topMargin=18 * mm, bottomMargin=13 * mm, title=f"Tech pack {sid} v{ver}",
                            author="KITETZU", subject=style.get("name_en", ""))
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return out_pdf


# ---------------------------------------------------------------- XLSX

def build_xlsx(style: dict, lib: C.Library, pr, poms: list[dict], out_xlsx: str) -> str:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    hfill = PatternFill("solid", fgColor="141416")
    hfont = Font(bold=True, color="FFFFFF")
    red = Font(color="E63322", bold=True)

    def sheet(title, head, rows, widths):
        ws = wb.create_sheet(title)
        ws.append(head)
        for c in ws[1]:
            c.fill, c.font = hfill, hfont
        for r in rows:
            ws.append([C.fmt(x, "") if not isinstance(x, (int, float)) else x for x in r])
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[ws.cell(1, i).column_letter].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
                if isinstance(c.value, str) and "TBD" in c.value:
                    c.font = red
        ws.freeze_panes = "A2"
        return ws

    wb.remove(wb.active)
    order = style.get("order") or {}
    block = lib.blocks[style["block"]]
    sheet("Overview", ["Field", "Value"], [
        ("Style", style["id"]), ("Name", style.get("name_en")), ("Collection", style.get("collection")),
        ("Status", style.get("status")), ("Version", style.get("version")), ("Base block", block.get("name")),
        ("Fit", block["generator"].get("fit")), ("Sizes", (style.get("pattern") or {}).get("sizes")),
        ("Sample size", (style.get("pattern") or {}).get("base_size")),
        ("Colourways", ", ".join(f"{c.get('name')} ({c.get('code')})" for c in style.get("colorways") or [])),
        ("Description", " ".join(str(style.get("description_en", "")).split())),
        ("Order quantity", order.get("quantity_total")), ("Target FOB (EUR)", order.get("target_fob_eur")),
        ("Ex-factory", order.get("ex_factory")), ("Supplier", order.get("supplier")),
        ("Seam allowance", pr.seam_allowance if pr else "TBD")], [22, 90])
    sizes = list(pr.sizes) if pr else []
    base = (style.get("pattern") or {}).get("base_size", "")
    sheet("Measurements", ["POM", "Description", "How to measure", "Tol ±"] + sizes
          + [f"Measured proto ({base})", "Fit comment"],
          [[r["code"], r["name"], r["how"], r["tol"]] + [r["values"].get(s) for s in sizes] + ["", ""] for r in poms],
          [7, 26, 48, 8] + [9] * len(sizes) + [18, 40])
    cws = [f"{c.get('name')} ({c.get('code')})" for c in style.get("colorways") or []]
    sheet("BOM", ["#", "Type", "Item", "Specification", "Placement", "Qty / consumption", "Status"] + cws,
          [[r["no"], r["type"], r["item"], r["spec"], r["placement"], r["cons"], r["status"]] + r["colors"]
           for r in bom_rows(style, lib, pr)], [5, 8, 30, 50, 30, 28, 11] + [30] * len(cws))
    sheet("Construction", ["#", "Operation", "Stitch (ISO 4915)", "Notes"],
          [[r["no"], r["op"], r["stitch"], r["notes"]] for r in construction_rows(style, lib)], [5, 40, 34, 80])
    sheet("Artwork", ["#", "Name", "Technique", "Zone", "Offset (cm)", "Size (cm)", "Colours", "File", "Notes"],
          [[a.get("id"), a.get("name"), a.get("technique"), a.get("zone"), a.get("offset_cm"), a.get("size_cm"),
            [lib.color(c).get("name") for c in a.get("colors") or []], a.get("file"), a.get("notes")]
           for a in style.get("artwork") or []], [5, 26, 26, 16, 18, 12, 20, 24, 50])
    head, rows = order_rows(style)
    sheet("Order", head, rows or [["size split", order.get("size_split")]], [14] + [9] * (len(head) - 1))
    os.makedirs(os.path.dirname(out_xlsx), exist_ok=True)
    wb.save(out_xlsx)
    return out_xlsx
