"""Style → sewing patterns (vendored generator), measurement chart (POM) and technical flats."""
from __future__ import annotations

import contextlib
import io
import json
import os
from dataclasses import dataclass, field

import common as C

C.generator_path()
import generate as GEN  # noqa: E402  (vendored sewing-pattern-generator)
import i18n as GI18N  # noqa: E402

FACTORY_MACHINES = ["sewing", "overlocker", "coverstitch"]   # industrial set: lockstitch, overlock, coverstitch
ZONE_DEFAULTS = {    # view, anchor and offset in cm: (view, from_hps, from_cf); + = wearer's left
    "chest_left": ("front", 18, 10), "chest_right": ("front", 18, -10), "chest_center": ("front", 20, 0),
    "hem_front": ("front", None, 0), "back_center": ("back", 22, 0), "back_yoke": ("back", 10, 0),
    "back_hem": ("back", None, 0), "sleeve_left": ("sleeve", None, 1), "sleeve_right": ("sleeve", None, -1),
    "hood": ("hood", None, 0),
}


@dataclass
class PatternResult:
    ok: bool
    sizes: list[str]
    finished: dict = field(default_factory=dict)        # size → finished_mm
    fabric_need: dict = field(default_factory=dict)     # size → {fabric group: need_mm}
    fabric_width: dict = field(default_factory=dict)    # fabric group → width_mm
    files: list[tuple[str, str]] = field(default_factory=list)   # (label, path)
    reports: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    pieces: list[dict] = field(default_factory=list)    # base size: name, cut, fabric
    seam_allowance: str = ""
    base_pattern: object = None
    failed_report: str = ""


def generator_spec(style: dict, lib: C.Library, lang: str = "en") -> tuple[dict, dict]:
    block = lib.blocks[style["block"]]
    g = block["generator"]
    pat = style.get("pattern") or {}
    main = lib.materials.get(block.get("main_material") or "", {})
    for line in style.get("bom") or []:          # the first material line is the main fabric
        if "material" in line:
            main = lib.materials.get(line["material"], main)
            break
    opts = dict(g.get("options") or {})
    opts["fit"] = g.get("fit", "normal")
    opts["fabric"] = g.get("fabric") or main.get("generator_fabric") or "woven"
    opts["title"] = f"{style['id']} {style.get('name_en') or ''}".strip()   # name on the pieces and in the files
    opts.update(pat.get("options") or {})
    if pat.get("construction_mm"):
        opts["construction"] = dict(pat["construction_mm"])
    widths = {}
    if isinstance(main.get("width_cm"), (int, float)):
        widths["Main fabric"] = main["width_cm"] * 10
    for line in style.get("bom") or []:
        m = lib.materials.get(line.get("material", ""), {})
        if m.get("generator_fabric") == "rib" and isinstance(m.get("width_cm"), (int, float)):
            widths["Rib knit"] = m["width_cm"] * 10
    spec = dict(garment=g["garment"], options=opts, language=lang, machines=list(FACTORY_MACHINES),
                fabric_widths_mm=widths or None)
    return spec, widths


def _run(spec: dict, quiet: bool = True) -> dict:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        res = GEN.run(spec, verbose=False)
    return res


def build_patterns(style: dict, lib: C.Library, out_dir: str, sizes: list[str] | None = None,
                   formats: list[str] | None = None, lang: str = "en", log=print) -> PatternResult:
    pat_cfg = style.get("pattern") or {}
    sizes = sizes or list(pat_cfg.get("sizes") or [])
    formats = formats or list(pat_cfg.get("formats") or ["a0", "dxf"])
    base_spec, widths = generator_spec(style, lib, lang)
    res = PatternResult(ok=True, sizes=sizes, fabric_width=widths)
    plain = [s for s in sizes if not lib.size_info(s).get("body_cm")]
    special = [s for s in sizes if lib.size_info(s).get("body_cm")]
    groups = ([("all", plain)] if plain else []) + [(s, [s]) for s in special]
    sid = style["id"]
    ver = style.get("version", 1)
    for label, group in groups:
        codes = [lib.size_info(s)["generator"] for s in group]
        sub = os.path.join(out_dir, "graded" if label == "all" else f"size_{label}")
        spec = dict(base_spec, out=sub, formats=formats, size=codes if len(codes) > 1 else codes[0],
                    basename=f"{sid}_v{ver}_{'-'.join(group)}")
        if label != "all":
            spec["measures_cm"] = dict(lib.size_info(label)["body_cm"])
        log(f"  Schnitt {', '.join(group)} ({', '.join(codes)}) …")
        r = _run(spec)
        report_path = os.path.join(sub, "validation_report.md")
        res.reports.append(report_path)
        if not r.get("ok"):
            res.ok = False
            res.failed_report = report_path
            log(f"  ❌ Prüfung fehlgeschlagen für {', '.join(group)} – siehe {report_path}")
            return res
        res.warnings += [f"{', '.join(group)}: {w}" for w in r.get("warnings") or []]
        if r.get("booklet_issues"):
            res.warnings.append(f"{', '.join(group)}: {len(r['booklet_issues'])} Hinweis(e) der Nähanleitungs-Prüfung")
        files = r.get("files") or {}
        js = files.get("Pattern data (JSON)")
        data = json.load(open(js, encoding="utf-8")) if js and os.path.exists(js) else {}
        if len(group) > 1:
            for s, row in zip(group, data.get("nested_sizes") or []):
                res.finished[s] = row.get("finished_mm") or {}
                res.fabric_need[s] = row.get("fabric_mm") or {}
        else:
            res.finished[group[0]] = data.get("finished_mm") or {}
            res.fabric_need[group[0]] = {k: v.get("need") for k, v in (data.get("fabric_mm") or {}).items()}
        if not res.pieces:
            res.pieces = [dict(name=p.get("name"), cut=p.get("cut_count"), mirror=p.get("mirror"),
                               fabric=p.get("fabric")) for p in data.get("pieces") or []]
            opts = data.get("options") or {}
            res.seam_allowance = (f"{opts.get('sa', 10) / 10:g} cm seams, {opts.get('hem_sa', 25) / 10:g} cm hems "
                                  "(included in the pattern)")
        res.notes += [n for n in (getattr(r.get("pattern"), "notes", None) or []) if n not in res.notes]
        for k, v in files.items():
            res.files.append((f"{k} [{', '.join(group)}]", v))
    # the base size, drafted again (no files) for the technical flats
    base = pat_cfg.get("base_size") if pat_cfg.get("base_size") in sizes else sizes[len(sizes) // 2]
    bspec = dict(base_spec, size=lib.size_info(base)["generator"])
    if lib.size_info(base).get("body_cm"):
        bspec["measures_cm"] = dict(lib.size_info(base)["body_cm"])
    with GI18N.language(lang), contextlib.redirect_stdout(io.StringIO()):
        res.base_pattern, _, _ = GEN.draft_from_spec(bspec)
    return res


# ---------------------------------------------------------------- measurement chart

def round_half(x: float) -> float:
    return round(x * 2) / 2


def pom_table(style: dict, lib: C.Library, pr: PatternResult) -> list[dict]:
    """Rows: code, name, how, tol, values{size: cm}; from the pattern plus style.extra_poms."""
    block = lib.blocks[style["block"]]
    tols = lib.sizes.get("tolerances_cm") or {}
    rows = []
    for key in block.get("poms") or []:
        d = lib.pom_definitions.get(key)
        if not d:
            continue
        vals = {}
        for s in pr.sizes:
            v = (pr.finished.get(s) or {}).get(d["from"])
            if isinstance(v, (int, float)):
                vals[s] = round_half(v * d.get("factor", 1.0) / 10.0)
        if vals:
            rows.append(dict(code=d.get("code", ""), key=key, name=d["name"], how=d.get("how", ""),
                             tol=tols.get(key, tols.get("default", 1.0)), values=vals, source="pattern"))
    n = len(rows)
    for i, e in enumerate(style.get("extra_poms") or []):
        rows.append(dict(code=e.get("code") or chr(ord("K") + i + max(0, n - 9)), key=f"extra{i}", name=e.get("name", ""),
                         how=e.get("how", ""), tol=e.get("tol", tols.get("default", 1.0)),
                         values={s: e.get("values", {}).get(s) for s in pr.sizes}, source="style"))
    return rows


# ---------------------------------------------------------------- technical flats

def _mirror_fold_marks(view: dict) -> dict:
    """Placement marks on pieces cut on the fold are drawn half; complete them (e.g. kangaroo pocket)."""
    import numpy as np
    from shapely.geometry import Polygon
    marks = []
    for style_, pts in view.get("marks", []):
        p = np.asarray(pts, float)
        if style_ == "placement" and len(p) >= 3 and min(abs(p[:, 0])) < 1.0 and (p[:, 0].max() <= 1 or p[:, 0].min() >= -1):
            try:
                u = Polygon(p).buffer(0).union(Polygon(p * [-1, 1]).buffer(0)).buffer(0.01).buffer(-0.01)
                if u.geom_type == "Polygon":
                    p = np.asarray(u.exterior.coords, float)
            except Exception:  # pragma: no cover - keep the original mark
                pass
        marks.append((style_, p))
    return dict(view, marks=marks)


def _anchor(view, name, zone_pc_key, pattern):
    """Landmarks of a view (mm): x of CF, y of HPS, y of the hem, bbox of a piece."""
    import numpy as np
    body = [np.asarray(r, float) for r, pc, z in view["layers"] if pc is not None and pc.key == name]
    pts = np.vstack(body) if body else np.vstack([np.asarray(r, float) for r, _, _ in view["layers"]])
    out = dict(cf=float((pts[:, 0].min() + pts[:, 0].max()) / 2), hps=float(pts[:, 1].max()), hem=float(pts[:, 1].min()))
    for r, pc, z in view["layers"]:
        if pc is not None and pc.key == zone_pc_key:
            a = np.asarray(r, float)
            out.setdefault("pcs", []).append((a.min(0), a.max(0)))
    return out


def marker_positions(view_name: str, view: dict, artwork: list[dict], pattern) -> list[tuple[str, float, float]]:
    """(label, x, y) of the artwork markers that belong to this view."""
    res = []
    for art in artwork:
        zone = art.get("zone")
        if zone not in ZONE_DEFAULTS:
            continue
        v, hps_cm, cf_cm = ZONE_DEFAULTS[zone]
        off = art.get("offset_cm") or {}
        if isinstance(off, dict):
            hps_cm = off.get("from_hps", hps_cm)
            cf_cm = off.get("from_cf", cf_cm)
        if v in ("front", "back"):
            if v != view_name:
                continue
            a = _anchor(view, view_name, None, pattern)
            sign = 1 if view_name == "front" else -1        # front view: wearer's left is on the right
            x = a["cf"] + sign * (cf_cm or 0) * 10
            y = a["hps"] - hps_cm * 10 if hps_cm is not None else a["hem"] + 100
            res.append((str(art.get("id", "?")), x, y))
        elif v == "sleeve":
            a = _anchor(view, view_name, "sleeve", pattern)
            want_right = (cf_cm > 0) == (view_name == "front")
            for lo, hi in a.get("pcs", []):
                cx = (lo[0] + hi[0]) / 2
                if (cx > a["cf"]) == want_right:
                    res.append((str(art.get("id", "?")), float(cx), float((lo[1] + hi[1]) / 2)))
        elif v == "hood" and view_name == "back":
            a = _anchor(view, view_name, "hood", pattern)
            for lo, hi in a.get("pcs", [])[:1]:
                res.append((str(art.get("id", "?")), float((lo[0] + hi[0]) / 2), float((lo[1] + hi[1]) / 2)))
    return res


def render_flats(pattern, artwork: list[dict], out_png: str, fill: str = "#ffffff", line: str | None = None,
                 dpi: int = 200) -> str | None:
    """Front + back technical flat of the base size (drawn from the pattern pieces) with artwork markers."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import diagrams as DG
    import views as V
    DG._CTX["pattern"] = pattern
    saved_pal, saved_ink = dict(DG.PALETTES), DG.INK
    try:
        for k, (_r, _b, tex) in saved_pal.items():
            DG.PALETTES[k] = (fill, "#e9e9e9", tex)
        if line:
            DG.INK = line
        views = V.garment_views(pattern)
        if not views:
            return None
        fig, axes = plt.subplots(1, len(views), figsize=(11, 5.6))
        axes = np.atleast_1d(axes)
        for ax, (name, view) in zip(axes, views.items()):
            view = _mirror_fold_marks(view)
            V.draw_view(ax, pattern, view, back=name == "back")
            for label, x, y in marker_positions(name, view, artwork, pattern):
                ax.plot([x], [y], marker="o", ms=17, mfc="#e63322", mec="white", mew=1.5, zorder=10)
                ax.text(x, y, label, ha="center", va="center", color="white", fontsize=7.5, fontweight="bold", zorder=11)
            ax.set_title("FRONT" if name == "front" else "BACK", fontsize=10, color="#141416")
        sx = max(np.ptp(a.get_xlim()) for a in axes)
        sy = max(np.ptp(a.get_ylim()) for a in axes)
        for a in axes:          # same scale for both views
            cx, cy = float(np.mean(a.get_xlim())), float(np.mean(a.get_ylim()))
            a.set_xlim(cx - sx / 2, cx + sx / 2)
            a.set_ylim(cy - sy / 2, cy + sy / 2)
        fig.tight_layout()
        os.makedirs(os.path.dirname(out_png), exist_ok=True)
        fig.savefig(out_png, dpi=dpi, facecolor="white", bbox_inches="tight", pad_inches=0.15)
        plt.close(fig)
        return out_png
    finally:
        DG.PALETTES.clear()
        DG.PALETTES.update(saved_pal)
        DG.INK = saved_ink


def measure_only(style: dict, lib: C.Library, sizes: list[str] | None = None, lang: str = "en", log=print) -> PatternResult:
    """Fast draft (no print files): finished measurements per size + sewability check, for early tech pack drafts."""
    import validate as GV
    pat_cfg = style.get("pattern") or {}
    sizes = sizes or list(pat_cfg.get("sizes") or [])
    base_spec, widths = generator_spec(style, lib, lang)
    res = PatternResult(ok=True, sizes=sizes, fabric_width=widths)
    base = pat_cfg.get("base_size") if pat_cfg.get("base_size") in sizes else sizes[len(sizes) // 2]
    for s in sizes:
        spec = dict(base_spec, size=lib.size_info(s)["generator"])
        if lib.size_info(s).get("body_cm"):
            spec["measures_cm"] = dict(lib.size_info(s)["body_cm"])
        with GI18N.language(lang), contextlib.redirect_stdout(io.StringIO()):
            pat, _, warn = GEN.draft_from_spec(spec)
            rep = GV.validate(pat)
        if not GV.is_ok(rep):
            res.ok = False
            res.failed_report = GV.to_markdown(rep)
            log(f"  ❌ Prüfung fehlgeschlagen für Größe {s}")
            return res
        res.finished[s] = dict(pat.finished or {})
        res.warnings += [f"{s}: {w}" for w in warn]
        if s == base:
            res.base_pattern = pat
            res.pieces = [dict(name=p.name, cut=p.cut_count, mirror=p.mirror, fabric=p.fabric) for p in pat.pieces]
            o = pat.options or {}
            res.seam_allowance = f"{o.get('sa', 10) / 10:g} cm seams, {o.get('hem_sa', 25) / 10:g} cm hems (included in the pattern)"
            res.notes = list(pat.notes or [])
    return res
