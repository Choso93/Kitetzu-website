#!/usr/bin/env python3
"""KITETZU design database: ideas, styles, collections, library and style references.

Usage (from anywhere in the repo):
  kdb.py list ideas|styles|collections|blocks|materials|trims|colors|refs [--status S] [--tag T]
  kdb.py show <ID or library key>          e.g. IDEA-0002, KTZ-A01-WB01, ARC-01, jersey-280, techwear
  kdb.py search <words …>                  full-text search across everything (incl. style references)
  kdb.py refs [<words …>] [--show ID]      style references (design-ontology, 65 fashion styles)
  kdb.py brand                             brand DNA (design/brand.yaml)
  kdb.py new idea "<title>" [--desc …] [--tags a,b] [--blocks b] [--refs r] [--colors c] [--collection C]
  kdb.py new style --block <block> --collection <C> --name-en "<name>" [--name-de …] [--from IDEA-…] [--id …]
  kdb.py new collection <ID> --name "<name>" [--launch YYYY-MM-DD] [--limit N]
  kdb.py set <ID> <field> <value>          change one top-level field (status, title, …), comments are kept
  kdb.py check [<ID>]                      consistency check (unknown keys, missing references, open TBDs)
  kdb.py moodboard <IDEA-… | collection> [--out file.html]
  kdb.py plan <collection>                 collection plan + time & action calendar back from the launch
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import json
import mimetypes
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

IDEA_STATUS = ["raw", "explore", "shortlist", "approved", "parked", "rejected"]
STYLE_STATUS = ["idea", "concept", "design", "techpack", "proto", "fit", "sms", "bulk", "released", "dropped"]
COLL_STATUS = ["planning", "development", "production", "released", "archived"]
ZONES = ["chest_left", "chest_right", "chest_center", "back_center", "back_yoke", "back_hem",
         "sleeve_left", "sleeve_right", "hood", "hem_front", "hem_back"]
CAT_CODES = {"tee": "TS", "crewneck": "CN", "hoodie": "HD", "zip": "ZH", "windbreaker": "WB", "pants": "PT",
             "cargo": "PT", "jogger": "PT", "shorts": "SH", "cap": "CP", "beanie": "BN", "jacket": "JK"}


# ---------------------------------------------------------------- loading helpers

def ideas() -> list[tuple[str, dict]]:
    return [(p, C.load_yaml(p)) for p in C.idea_files()]


def styles() -> list[tuple[str, dict]]:
    return [(p, C.load_yaml(p)) for p in C.style_files()]


def collections() -> list[tuple[str, dict]]:
    return [(p, C.load_yaml(p)) for p in C.collection_files()]


def refs() -> list[dict]:
    out = []
    for p in C.ref_files():
        with open(p, encoding="utf-8") as f:
            out.append(json.load(f))
    return out


def ref_by_id(rid: str) -> dict | None:
    p = os.path.join(C.LIB, "stil-referenzen", "styles", f"{rid}.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return None


def flat_text(obj) -> str:
    if isinstance(obj, dict):
        return " ".join(f"{k} {flat_text(v)}" for k, v in obj.items())
    if isinstance(obj, list):
        return " ".join(flat_text(v) for v in obj)
    return str(obj)


def rel(p: str) -> str:
    return os.path.relpath(p, C.ROOT)


# ---------------------------------------------------------------- list / show / search

def cmd_list(a):
    lib = C.Library.load()
    what = a.what
    st, tag = (a.status or "").lower(), (a.tag or "").lower()

    def keep(d):
        if st and str(d.get("status", "")).lower() != st:
            return False
        if tag and tag not in [str(t).lower() for t in d.get("tags") or []]:
            return False
        return True

    if what == "ideas":
        rows = [(d.get("id"), d.get("status"), d.get("title"), C.fmt(d.get("tags")), C.fmt(d.get("collection_target")))
                for _, d in ideas() if keep(d)]
        table(["ID", "Status", "Titel", "Tags", "Ziel-Kollektion"], rows)
    elif what == "styles":
        rows = []
        for p, d in styles():
            if keep(d):
                rows.append((d.get("id"), d.get("status"), d.get("name_de") or d.get("name_en"), d.get("collection"),
                             d.get("block"), len(C.count_tbd(d))))
        table(["ID", "Status", "Name", "Kollektion", "Grundschnitt", "offen (TBD)"], rows)
    elif what == "collections":
        rows = [(d.get("id"), d.get("status"), d.get("name"), C.fmt(d.get("launch")), C.fmt(d.get("limit_total")),
                 C.fmt(d.get("styles"))) for _, d in collections() if keep(d)]
        table(["ID", "Status", "Name", "Launch", "Limit", "Styles"], rows)
    elif what == "blocks":
        table(["Key", "Name", "Generator", "Passform", "Hauptstoff"],
              [(k, b.get("name"), b["generator"]["garment"], b["generator"].get("fit"), b.get("main_material"))
               for k, b in lib.blocks.items()])
    elif what == "materials":
        table(["Key", "Name", "Zusammensetzung", "g/m²", "Breite cm", "Status"],
              [(k, m.get("name"), m.get("composition"), m.get("weight_gsm"), m.get("width_cm"), m.get("status"))
               for k, m in lib.materials.items()])
    elif what == "trims":
        table(["Key", "Name", "Kategorie", "Status"],
              [(k, t.get("name"), t.get("category"), t.get("status")) for k, t in lib.trims.items()])
    elif what == "colors":
        table(["Key", "Code", "Name", "Hex", "Pantone", "Status"],
              [(k, c.get("code"), c.get("name"), c.get("hex"), c.get("pantone"), c.get("status"))
               for k, c in lib.colors.items()])
    elif what == "refs":
        table(["ID", "Name", "Zeitraum", "Kurzbeschreibung"],
              [(r["id"], r.get("name"), (r.get("time_period") or {}).get("label", ""), short(r.get("summary"), 90))
               for r in refs()])
    else:
        raise SystemExit(f"Unbekannt: {what}")


def short(s, n=80) -> str:
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def table(head, rows):
    rows = [[C.fmt(c) for c in r] for r in rows]
    if not rows:
        print("(keine Einträge)")
        return
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(x.replace("|", "/") for x in r) + " |")
    print(f"\n{len(rows)} Einträge")


def cmd_show(a):
    key = a.id
    rec = C.find_record(key)
    if rec:
        with open(rec[1], encoding="utf-8") as f:
            print(f"# {rel(rec[1])}\n")
            print(f.read())
        if rec[0] == "idea":
            folder = os.path.dirname(rec[1])
            extra = [x for x in sorted(os.listdir(folder)) if x != "idea.yaml"]
            if extra:
                print("Dateien im Ideen-Ordner: " + ", ".join(extra))
        return
    lib = C.Library.load()
    for name, d in (("materials", lib.materials), ("trims", lib.trims), ("colors", lib.colors), ("blocks", lib.blocks)):
        if key in d:
            print(f"# library/{name}.yaml → {key}\n")
            print(C.yaml.safe_dump(d[key], allow_unicode=True, sort_keys=False))
            return
    r = ref_by_id(key)
    if r:
        print_ref(r, full=True)
        return
    raise SystemExit(f"Nichts gefunden für {key!r}. Tipp: kdb.py search {key}")


def cmd_search(a):
    words = [w.lower() for w in a.words]
    hits = []

    def score(text):
        t = text.lower()
        return sum(t.count(w) for w in words) if all(w in t for w in words) else 0

    for p, d in ideas():
        s = score(flat_text(d))
        if s:
            hits.append((s, "Idee", d.get("id"), d.get("title"), rel(p)))
    for p, d in styles():
        s = score(flat_text(d))
        if s:
            hits.append((s, "Style", d.get("id"), d.get("name_de") or d.get("name_en"), rel(p)))
    for p, d in collections():
        s = score(flat_text(d))
        if s:
            hits.append((s, "Kollektion", d.get("id"), d.get("name"), rel(p)))
    lib = C.Library.load()
    for name, dd in (("Stoff", lib.materials), ("Zutat", lib.trims), ("Farbe", lib.colors), ("Grundschnitt", lib.blocks)):
        for k, v in dd.items():
            s = score(k + " " + flat_text(v))
            if s:
                hits.append((s, name, k, v.get("name"), "design/library"))
    for r in refs():
        s = score(flat_text(r))
        if s:
            hits.append((s, "Stil-Referenz", r["id"], r.get("name"), "kdb.py refs --show " + r["id"]))
    hits.sort(key=lambda h: -h[0])
    table(["Treffer", "Art", "ID", "Name", "Ort"], hits[: a.limit])


# ---------------------------------------------------------------- style references

def print_ref(r: dict, full: bool = False):
    ph = r.get("philosophy") or {}
    sil = r.get("silhouette") or {}
    fab = r.get("fabrics") or {}
    con = r.get("construction") or {}
    print(f"## {r.get('name')} ({r['id']}) · {(r.get('time_period') or {}).get('label', '')} · {r.get('region', '')}")
    print(short(r.get("summary"), 400))
    if ph.get("core_thesis"):
        print(f"\nKernidee: {ph['core_thesis']}")
    pr = ph.get("design_principles") or []
    if pr:
        print("Prinzipien:")
        for x in pr if full else pr[:4]:
            print(f"  - {x}")
    if full:
        if sil:
            print(f"Silhouette: {sil.get('shape', '')} Passform: {sil.get('fit', '')}")
        if fab:
            print(f"Stoffe: {C.fmt(fab.get('primary'))} (meiden: {C.fmt(fab.get('avoid'))})")
        if con:
            print(f"Konstruktion: {C.fmt(con.get('methods'))}. Details: {con.get('details', '')}")
        ap = ph.get("anti_patterns") or []
        if ap:
            print("Anti-Patterns: " + "; ".join(ap))
        print("\nQuelle: design-ontology (CC BY 4.0), design/library/stil-referenzen/QUELLE.md")
    print()


def cmd_refs(a):
    if a.show:
        r = ref_by_id(a.show)
        if not r:
            raise SystemExit(f"Stil-Referenz {a.show!r} nicht gefunden (kdb.py list refs).")
        print_ref(r, full=True)
        return
    words = [w.lower() for w in a.words]
    rs = refs()
    if words:
        rs = [r for r in rs if all(w in flat_text(r).lower() for w in words)]
    for r in rs[: a.limit]:
        print_ref(r, full=False)
    print(f"{len(rs)} Stil-Referenzen" + (f" (gezeigt: {min(len(rs), a.limit)})" if len(rs) > a.limit else ""))


def cmd_brand(_a):
    with open(os.path.join(C.DESIGN, "brand.yaml"), encoding="utf-8") as f:
        print(f.read())


# ---------------------------------------------------------------- new records

def next_idea_id() -> str:
    n = 0
    for p in C.idea_files():
        m = re.match(r"IDEA-(\d+)", os.path.basename(os.path.dirname(p)))
        if m:
            n = max(n, int(m.group(1)))
    return f"IDEA-{n + 1:04d}"


def ylist(s) -> str:
    items = [x.strip() for x in (s or "").split(",") if x.strip()]
    return "[" + ", ".join(items) + "]"


def yq(s: str) -> str:
    """A YAML-safe scalar (quoted when needed)."""
    return json.dumps(s, ensure_ascii=False) if re.search(r"[:#\[\]{},&*!|>'\"%@`]", s) or s != s.strip() else s


def cmd_new(a):
    if a.kind == "idea":
        return new_idea(a)
    if a.kind == "style":
        return new_style(a)
    if a.kind == "collection":
        return new_collection(a)


def new_idea(a):
    if not a.title:
        raise SystemExit('Titel fehlt: kdb.py new idea "Titel"')
    iid = next_idea_id()
    folder = os.path.join(C.DESIGN, "ideas", f"{iid}-{C.slug(a.title)}")
    os.makedirs(folder, exist_ok=False)
    desc = a.desc or "TBD – Beschreibung der Idee"
    text = f"""# Ideen-Karte – Kreativphase. Status: raw | explore | shortlist | approved (→ Style) | parked | rejected
id: {iid}
title: {yq(a.title)}
status: raw
created: {C.today()}
author: {yq(a.author or "team")}
collection_target: {yq(a.collection or "TBD")}
blocks: {ylist(a.blocks)}            # Grundschnitte aus library/blocks.yaml
tags: {ylist(a.tags)}
style_refs: {ylist(a.refs)}          # IDs aus library/stil-referenzen (kdb.py refs …)
colors: {ylist(a.colors)}            # Keys aus library/colors.yaml
description: >-
  {desc}
why_kitetzu: >-
  {a.why or "TBD – Was macht die Idee typisch KITETZU (Marken-DNA in design/brand.yaml)?"}
references: []                 # Bilder/Skizzen in diesem Ordner ablegen und hier auflisten
notes: []
ip_check: offen                # offen | ok – keine fremden Figuren, Logos, Namen, Szenen
"""
    with open(os.path.join(folder, "idea.yaml"), "w", encoding="utf-8") as f:
        f.write(text)
    print(f"Angelegt: {rel(folder)}/idea.yaml ({iid})")
    print("Bilder, Skizzen oder Screenshots in diesen Ordner legen und unter references: eintragen.")


def coll_short(coll: str) -> str:
    m = re.match(r"([A-Za-z]+)[-_ ]?(\d+)$", coll or "")
    if m:
        return f"{m.group(1)[0].upper()}{int(m.group(2)):02d}"
    return re.sub(r"[^A-Z0-9]", "", (coll or "X").upper())[:4] or "X"


def next_style_id(coll: str, block_key: str) -> str:
    code = CAT_CODES.get(block_key.split("-")[0], block_key[:2].upper())
    prefix = f"KTZ-{coll_short(coll)}-{code}"
    n = 0
    for p in C.style_files():
        m = re.match(re.escape(prefix) + r"(\d+)$", os.path.basename(os.path.dirname(p)))
        if m:
            n = max(n, int(m.group(1)))
    return f"{prefix}{n + 1:02d}"


def new_style(a):
    lib = C.Library.load()
    if not a.block or a.block not in lib.blocks:
        raise SystemExit(f"--block fehlt/unbekannt. Verfügbar: {', '.join(lib.blocks)}")
    if not a.collection:
        raise SystemExit("--collection fehlt (z. B. ARC-02; neu anlegen mit kdb.py new collection)")
    block = lib.blocks[a.block]
    idea = {}
    if a.source:
        rec = C.find_record(a.source)
        if not rec or rec[0] != "idea":
            raise SystemExit(f"Idee {a.source!r} nicht gefunden")
        idea = C.load_yaml(rec[1])
        if idea.get("ip_check") != "ok":
            print(f"⚠️ IP-Check von {idea.get('id')} ist '{idea.get('ip_check')}' – vor dem Tech Pack klären "
                  f"(keine fremden Figuren, Logos, Namen) und dann: kdb.py set {idea.get('id')} ip_check ok")
    sid = a.id or next_style_id(a.collection, a.block)
    folder = os.path.join(C.DESIGN, "styles", sid)
    if os.path.exists(folder):
        raise SystemExit(f"{rel(folder)} existiert schon")
    os.makedirs(os.path.join(folder, "artwork"))
    name_en = a.name_en or idea.get("title") or "TBD"
    name_de = a.name_de or idea.get("title") or name_en
    sizes = list((lib.sizes.get("sizes") or {}).keys())
    default_sizes = [s for s in ("S", "M", "L", "XL") if s in sizes] or sizes
    colors = idea.get("colors") or []
    main = block.get("main_material", "TBD")
    if colors:
        parts = ", ".join([f"body: {colors[0]}"] + [f"accent{i or ''}: {c}" for i, c in enumerate(colors[1:])])
        c0 = lib.color(colors[0])
        cw = f"  - code: {c0.get('code', 'TBD')}\n    name: {c0.get('name', 'TBD')}\n    parts: {{{parts}}}"
    else:
        cw = "  - code: TBD\n    name: TBD\n    parts: {body: TBD}"
    bom = [f"  - {{material: {main}, placement: \"Body, sleeves\", color_part: body}}"]
    if block["generator"]["garment"] in ("tshirt_basic", "hoodie"):      # rib neckband / cuffs / hem band
        bom.append("  - {material: rib-2x2, placement: \"Neckband / cuffs / hem band\", color_part: body}")
    bom += ["  - {trim: label-main, placement: CB neck, qty: 1}",
            "  - {trim: label-size, placement: Next to main label, qty: 1}",
            "  - {trim: label-care, placement: \"Left side seam, 15 cm above hem\", qty: 1}",
            "  - {trim: hangtag, placement: Through care label, qty: 1}",
            "  - {trim: polybag, placement: Packing, qty: 1}"]
    desc_de = " ".join(str(idea.get("description") or "TBD").split())
    text = f"""# Style-Spezifikation – Grundlage für Schnittmuster und Tech Pack (Felderklärung: kitetzu-design/references/style-spec.md)
# Lieferantentaugliche Texte (name_en, description_en, placement, notes …) auf Englisch. TBD = offen.
id: {sid}
name_en: {yq(name_en)}
name_de: {yq(name_de)}
collection: {a.collection}
status: design              # idea | concept | design | techpack | proto | fit | sms | bulk | released | dropped
version: 1
updated: {C.today()}
source_ideas: [{idea.get("id", "")}]

description_de: >-
  {desc_de}
description_en: >-
  TBD

block: {a.block}
pattern:
  sizes: [{", ".join(default_sizes)}]
  base_size: {lib.sizes.get("base_size", "M")}
  formats: [a0, dxf]
  options: {{}}
  construction_mm: {{}}

colorways:
{cw}

bom:
{chr(10).join(bom)}

artwork: []                 # id, name, technique, zone ({" | ".join(ZONES)}), offset_cm, size_cm, colors, file, notes
construction_extra: []

labels_packaging:
  care_instructions: TBD
  country_of_origin: TBD
  folding: TBD

order:
  quantity_total: TBD
  size_split: TBD
  target_fob_eur: TBD
  retail_eur: TBD
  ex_factory: TBD
  supplier: TBD

extra_poms: []
open_questions: []

revisions:
  - {{version: 1, date: {C.today()}, note: "Angelegt{(' aus ' + idea['id']) if idea.get('id') else ''}"}}
"""
    with open(os.path.join(folder, "style.yaml"), "w", encoding="utf-8") as f:
        f.write(text)
    print(f"Angelegt: {rel(folder)}/style.yaml ({sid}), Grundschnitt {a.block}")
    coll = C.find_record(a.collection)
    if coll and coll[0] == "collection":
        if C.add_to_list(coll[1], "styles", sid):
            print(f"Kollektion {a.collection}: {sid} unter styles eingetragen")
    else:
        print(f"Hinweis: Kollektion {a.collection} gibt es noch nicht – kdb.py new collection {a.collection} --name …")
    if idea:
        C.set_field(C.find_record(idea["id"])[1], "status", "approved")
        print(f"Idee {idea['id']} → status: approved")
    print("Artwork-Dateien in artwork/ ablegen. Danach: build.py " + sid)


def new_collection(a):
    cid = (a.title or "").strip().upper()
    if not cid:
        raise SystemExit("ID fehlt: kdb.py new collection ARC-02 --name …")
    p = os.path.join(C.DESIGN, "collections", f"{cid}.yaml")
    if os.path.exists(p):
        raise SystemExit(f"{rel(p)} existiert schon")
    text = f"""id: {cid}
name: {yq(a.name or cid)}
kanji: TBD
status: planning            # planning | development | production | released | archived
launch: {a.launch or "TBD"}
limit_total: {a.limit or "TBD"}
restock: false
styles: []
story_de: TBD
"""
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"Angelegt: {rel(p)}")


def cmd_set(a):
    rec = C.find_record(a.id)
    if not rec:
        raise SystemExit(f"{a.id!r} nicht gefunden")
    allowed = {"idea": IDEA_STATUS, "style": STYLE_STATUS, "collection": COLL_STATUS}[rec[0]]
    if a.field == "status" and a.value not in allowed:
        raise SystemExit(f"Status {a.value!r} ungültig. Erlaubt: {', '.join(allowed)}")
    value = yq(a.value)
    if not C.set_field(rec[1], a.field, value):
        raise SystemExit(f"Feld {a.field!r} nicht als einfaches Feld in {rel(rec[1])} gefunden – Datei direkt bearbeiten.")
    if rec[0] == "style" and a.field != "updated":
        C.set_field(rec[1], "updated", C.today())
    print(f"{a.id}: {a.field} = {a.value}")


# ---------------------------------------------------------------- check

def check_style(d: dict, lib: C.Library) -> list[str]:
    errs = []
    if d.get("block") not in lib.blocks:
        errs.append(f"block {d.get('block')!r} fehlt in library/blocks.yaml")
    sizes = (lib.sizes.get("sizes") or {})
    pat = d.get("pattern") or {}
    for s in pat.get("sizes") or []:
        if s not in sizes:
            errs.append(f"Größe {s!r} fehlt in library/sizes.yaml")
    if pat.get("base_size") not in (pat.get("sizes") or []):
        errs.append(f"base_size {pat.get('base_size')!r} ist nicht in pattern.sizes")
    parts = set()
    for cw in d.get("colorways") or []:
        for part, col in (cw.get("parts") or {}).items():
            parts.add(part)
            if not C.is_tbd(col) and col not in lib.colors:
                errs.append(f"Farbe {col!r} (Colorway {cw.get('code')}) fehlt in library/colors.yaml")
    for i, line in enumerate(d.get("bom") or []):
        if "material" in line and line["material"] not in lib.materials:
            errs.append(f"bom[{i}]: Stoff {line['material']!r} fehlt in library/materials.yaml")
        if "trim" in line and line["trim"] not in lib.trims:
            errs.append(f"bom[{i}]: Zutat {line['trim']!r} fehlt in library/trims.yaml")
        cp = line.get("color_part")
        if cp and parts and cp not in parts:
            errs.append(f"bom[{i}]: color_part {cp!r} kommt in keinem Colorway vor")
    for art in d.get("artwork") or []:
        z = art.get("zone")
        if not C.is_tbd(z) and z not in ZONES:
            errs.append(f"artwork {art.get('id')}: zone {z!r} unbekannt ({', '.join(ZONES)})")
        f = art.get("file")
        if f and not C.is_tbd(f):
            p = os.path.join(C.DESIGN, "styles", d["id"], f)
            if not os.path.exists(p):
                errs.append(f"artwork {art.get('id')}: Datei {f} fehlt im Style-Ordner")
    ss = (d.get("order") or {}).get("size_split")
    if isinstance(ss, dict):
        for k in ss:
            if k not in (pat.get("sizes") or []) and k not in [cw.get("code") for cw in d.get("colorways") or []]:
                errs.append(f"order.size_split: {k!r} ist weder Größe noch Colorway-Code")
    return errs


def cmd_check(a):
    lib = C.Library.load()
    ref_ids = {os.path.splitext(os.path.basename(p))[0] for p in C.ref_files()}
    style_ids = {d.get("id") for _, d in styles()}
    total = 0
    target = (a.id or "").upper()

    def report(label, errs, tbd):
        nonlocal total
        total += len(errs)
        state = "❌" if errs else "✅"
        print(f"{state} {label}: {len(errs)} Fehler, {len(tbd)} offene Punkte (TBD)")
        for e in errs:
            print(f"    - {e}")
        if a.verbose:
            for t in tbd:
                print(f"    · offen: {t}")

    for p, d in ideas():
        if target and not str(d.get("id", "")).upper().startswith(target):
            continue
        errs = [f"style_ref {r!r} unbekannt" for r in d.get("style_refs") or [] if r not in ref_ids]
        errs += [f"block {b!r} unbekannt" for b in d.get("blocks") or [] if b not in lib.blocks]
        errs += [f"Farbe {c!r} unbekannt" for c in d.get("colors") or [] if c not in lib.colors]
        if d.get("status") == "approved" and d.get("ip_check") != "ok":
            errs.append("status approved, aber ip_check ist nicht 'ok'")
        report(f"Idee {d.get('id')}", errs, C.count_tbd(d))
    for p, d in styles():
        if target and str(d.get("id", "")).upper() != target:
            continue
        report(f"Style {d.get('id')}", check_style(d, lib), C.count_tbd(d))
    for p, d in collections():
        if target and str(d.get("id", "")).upper() != target:
            continue
        errs = [f"Style {s!r} existiert nicht" for s in d.get("styles") or [] if s not in style_ids]
        report(f"Kollektion {d.get('id')}", errs, C.count_tbd(d))
    print(f"\n{'Keine Fehler.' if not total else f'{total} Fehler.'}"
          + ("" if a.verbose else " (-v zeigt alle offenen Punkte)"))
    return 1 if total else 0


# ---------------------------------------------------------------- moodboard

def img_tag(path: str) -> str:
    mime = mimetypes.guess_type(path)[0] or ""
    if not mime.startswith("image/") or os.path.getsize(path) > 6_000_000:
        return ""
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f'<figure><img src="data:{mime};base64,{b64}" alt=""><figcaption>{html.escape(os.path.basename(path))}</figcaption></figure>'


def cmd_moodboard(a):
    lib = C.Library.load()
    rec = C.find_record(a.id)
    if not rec or rec[0] not in ("idea", "collection"):
        raise SystemExit("Moodboard gibt es für Ideen (IDEA-…) und Kollektionen.")
    kind, path = rec
    d = C.load_yaml(path)
    items = []
    if kind == "idea":
        items = [(path, d)]
        title = f"{d.get('id')} · {d.get('title')}"
    else:
        cid = d.get("id")
        items = [(p, i) for p, i in ideas() if str(i.get("collection_target", "")).upper() == str(cid).upper()]
        title = f"{cid} · {d.get('name')}"
    brand = lib.brand
    colors, ref_ids, tags, imgs, cards = [], [], [], [], []
    for p, i in items:
        colors += [c for c in i.get("colors") or [] if c not in colors]
        ref_ids += [r for r in i.get("style_refs") or [] if r not in ref_ids]
        tags += [t for t in i.get("tags") or [] if t not in tags]
        folder = os.path.dirname(p)
        imgs += [img_tag(os.path.join(folder, f)) for f in sorted(os.listdir(folder))
                 if f != "idea.yaml" and os.path.isfile(os.path.join(folder, f))]
        cards.append(f"<div class='card'><h3>{html.escape(str(i.get('id')))} · {html.escape(str(i.get('title')))}</h3>"
                     f"<p>{html.escape(' '.join(str(i.get('description', '')).split()))}</p>"
                     f"<p class='why'>{html.escape(' '.join(str(i.get('why_kitetzu', '')).split()))}</p>"
                     f"<p class='meta'>Status {html.escape(str(i.get('status')))} · Grundschnitte "
                     f"{html.escape(C.fmt(i.get('blocks')))} · IP-Check {html.escape(str(i.get('ip_check')))}</p></div>")
    sw = "".join(f"<div class='sw'><span style='background:{html.escape(lib.color(c).get('hex', '#ccc'))}'></span>"
                 f"<b>{html.escape(str(lib.color(c).get('name')))}</b><small>{html.escape(str(lib.color(c).get('hex')))}"
                 f" · Pantone {html.escape(str(lib.color(c).get('pantone')))}</small></div>" for c in colors)
    refs_html = ""
    for rid in ref_ids:
        r = ref_by_id(rid)
        if not r:
            continue
        ph = r.get("philosophy") or {}
        pr = "".join(f"<li>{html.escape(x)}</li>" for x in (ph.get("design_principles") or [])[:4])
        ap = "".join(f"<li>{html.escape(x)}</li>" for x in (ph.get("anti_patterns") or [])[:3])
        refs_html += (f"<div class='card ref'><h3>{html.escape(r.get('name', rid))}</h3>"
                      f"<p>{html.escape(r.get('summary', ''))}</p><h4>Prinzipien</h4><ul>{pr}</ul>"
                      f"<h4>Vermeiden</h4><ul>{ap}</ul></div>")
    principles = "".join(f"<li>{html.escape(x)}</li>" for x in brand.get("design_principles") or [])
    imgs_html = "".join(x for x in imgs if x) or "<p class='empty'>Noch keine Bilder – Referenzen, Skizzen oder Screenshots in den Ideen-Ordner legen.</p>"
    doc = f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>Moodboard {html.escape(title)}</title>
<style>
body{{margin:0;background:#0a0a0b;color:#ececee;font:14px/1.5 Inter,system-ui,sans-serif}}
header{{padding:40px 48px 24px;border-bottom:1px solid #26262b}}
h1{{font:400 56px/1 'Bebas Neue',Impact,sans-serif;letter-spacing:.03em;margin:0 0 8px}}
h2{{font:400 28px/1 'Bebas Neue',Impact,sans-serif;letter-spacing:.05em;color:#e63322;margin:32px 0 12px}}
h3{{margin:0 0 6px;font-size:15px}} h4{{margin:10px 0 2px;font-size:12px;text-transform:uppercase;letter-spacing:.12em;color:#9a9aa2}}
main{{padding:0 48px 48px}} .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}}
.card{{background:#141416;border:1px solid #26262b;padding:16px}} .why{{color:#e63322}} .meta{{color:#8a8a92;font-size:12px}}
.sw{{display:inline-flex;flex-direction:column;margin:0 16px 16px 0;width:150px}}
.sw span{{display:block;height:90px;border:1px solid #333}} .sw small{{color:#8a8a92}}
figure{{margin:0}} img{{width:100%;display:block;background:#1a1a1d}} figcaption{{font-size:11px;color:#8a8a92}}
.tags span{{display:inline-block;border:1px solid #e63322;padding:2px 8px;margin:0 6px 6px 0;font-size:12px;text-transform:uppercase;letter-spacing:.1em}}
.kanji{{position:fixed;right:24px;bottom:-30px;font:200px serif;color:transparent;-webkit-text-stroke:1px rgba(255,255,255,.12)}}
.empty{{color:#8a8a92}} ul{{margin:4px 0;padding-left:18px}}
</style></head><body>
<div class="kanji">{html.escape(str(brand.get('kanji', '')))}</div>
<header><div class="meta">{html.escape(str(brand.get('name', 'KITETZU')))} · Moodboard · {C.today()}</div>
<h1>{html.escape(title)}</h1><div>{html.escape(str(brand.get('claim', '')))}</div></header>
<main>
<h2>Ideen</h2><div class="grid">{''.join(cards) or "<p class='empty'>Keine Ideen mit dieser Ziel-Kollektion.</p>"}</div>
<h2>Bilder &amp; Referenzen</h2><div class="grid">{imgs_html}</div>
<h2>Farben</h2><div>{sw or "<p class='empty'>Keine Farben gewählt.</p>"}</div>
<h2>Schlagworte</h2><div class="tags">{''.join(f'<span>{html.escape(str(t))}</span>' for t in tags)}</div>
<h2>Stil-Referenzen</h2><div class="grid">{refs_html or "<p class='empty'>Keine Stil-Referenzen verknüpft.</p>"}</div>
<h2>Marken-Leitplanken</h2><div class="card"><ul>{principles}</ul></div>
<p class="meta">Stil-Referenzen: design-ontology (CC BY 4.0). Nur eigene Gestaltung – keine fremden Figuren, Logos oder Namen.</p>
</main></body></html>"""
    out = a.out or os.path.join(C.OUT, "moodboards", f"{C.slug(title)}.html")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"Moodboard: {out}")


# ---------------------------------------------------------------- plan

def parse_date(v) -> dt.date | None:
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    if isinstance(v, str):
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", v)
        if m:
            return dt.date(*map(int, m.groups()))
    return None


def cmd_plan(a):
    lib = C.Library.load()
    rec = C.find_record(a.id)
    if not rec or rec[0] != "collection":
        raise SystemExit(f"Kollektion {a.id!r} nicht gefunden (design/collections/).")
    d = C.load_yaml(rec[1])
    print(f"# Kollektionsplan {d.get('id')} – {d.get('name')}\n")
    print(f"Status: {d.get('status')} · Launch: {C.fmt(d.get('launch'))} · Limit: {C.fmt(d.get('limit_total'))} Stück"
          f" · Restock: {C.fmt(d.get('restock'))}\n")
    rows, qty_sum, qty_known = [], 0, True
    for sid in d.get("styles") or []:
        rec_s = C.find_record(sid)
        if not rec_s:
            rows.append((sid, "FEHLT", "", "", "", ""))
            continue
        s = C.load_yaml(rec_s[1])
        q = (s.get("order") or {}).get("quantity_total")
        if isinstance(q, (int, float)):
            qty_sum += q
        else:
            qty_known = False
        cws = ", ".join(str(c.get("name")) for c in s.get("colorways") or [])
        rows.append((sid, s.get("name_de") or s.get("name_en"), s.get("status"), s.get("block"), cws,
                     C.fmt(q), len(C.count_tbd(s))))
    print("## Styles\n")
    table(["Style", "Name", "Status", "Grundschnitt", "Colorways", "Menge", "offen"], rows)
    lim = d.get("limit_total")
    if isinstance(lim, int):
        note = "" if qty_known else " (nicht alle Mengen bekannt)"
        flag = " ⚠️ über dem Limit" if qty_sum > lim else ""
        print(f"\nMengen: {qty_sum} von {lim}{note}{flag}")
    launch = parse_date(d.get("launch"))
    print("\n## Zeitplan (Time & Action)\n")
    if not launch:
        print("Launch-Datum fehlt – mit `kdb.py set " + str(d.get("id")) + " launch YYYY-MM-DD` setzen.")
        return
    today = dt.date.today()
    rows = []
    for m in (lib.calendar.get("milestones") or []):
        day = launch - dt.timedelta(weeks=m["weeks_before_launch"])
        state = "vorbei" if day < today else ("diese Woche" if (day - today).days < 7 else f"in {(day - today).days} Tagen")
        rows.append((day.isoformat(), m.get("name_de", m["key"]), f"{-m['weeks_before_launch']} Wo." if m['weeks_before_launch'] else "Launch", state))
    table(["Datum", "Meilenstein", "vor Launch", "Stand"], rows)
    first = min((launch - dt.timedelta(weeks=m["weeks_before_launch"]) for m in lib.calendar.get("milestones") or []),
                default=launch)
    if first < today:
        print(f"\n⚠️ Der Zeitplan hätte am {first.isoformat()} beginnen müssen – mit dem Lieferanten "
              "verkürzte Vorlaufzeiten klären oder den Launch verschieben. (Vorlagen: design/library/calendar.yaml)")


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description="KITETZU Design-Datenbank", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("what", choices=["ideas", "styles", "collections", "blocks", "materials", "trims", "colors", "refs"])
    p.add_argument("--status")
    p.add_argument("--tag")
    p.set_defaults(fn=cmd_list)
    p = sub.add_parser("show")
    p.add_argument("id")
    p.set_defaults(fn=cmd_show)
    p = sub.add_parser("search")
    p.add_argument("words", nargs="+")
    p.add_argument("--limit", type=int, default=30)
    p.set_defaults(fn=cmd_search)
    p = sub.add_parser("refs")
    p.add_argument("words", nargs="*")
    p.add_argument("--show")
    p.add_argument("--limit", type=int, default=8)
    p.set_defaults(fn=cmd_refs)
    p = sub.add_parser("brand")
    p.set_defaults(fn=cmd_brand)
    p = sub.add_parser("new")
    p.add_argument("kind", choices=["idea", "style", "collection"])
    p.add_argument("title", nargs="?", help="Titel der Idee bzw. ID der Kollektion")
    p.add_argument("--desc")
    p.add_argument("--why")
    p.add_argument("--author")
    p.add_argument("--tags")
    p.add_argument("--blocks")
    p.add_argument("--refs")
    p.add_argument("--colors")
    p.add_argument("--collection")
    p.add_argument("--block")
    p.add_argument("--name-en")
    p.add_argument("--name-de")
    p.add_argument("--name")
    p.add_argument("--from", dest="source")
    p.add_argument("--id")
    p.add_argument("--launch")
    p.add_argument("--limit")
    p.set_defaults(fn=cmd_new)
    p = sub.add_parser("set")
    p.add_argument("id")
    p.add_argument("field")
    p.add_argument("value")
    p.set_defaults(fn=cmd_set)
    p = sub.add_parser("check")
    p.add_argument("id", nargs="?")
    p.add_argument("-v", "--verbose", action="store_true")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("moodboard")
    p.add_argument("id")
    p.add_argument("--out")
    p.set_defaults(fn=cmd_moodboard)
    p = sub.add_parser("plan")
    p.add_argument("id")
    p.set_defaults(fn=cmd_plan)
    a = ap.parse_args(argv)
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
