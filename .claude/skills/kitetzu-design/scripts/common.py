"""Shared helpers for the KITETZU design skill: paths, YAML loading, the design library."""
from __future__ import annotations

import datetime as _dt
import glob
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field

import yaml

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GENERATOR_DIR = os.path.join(os.path.dirname(SKILL_DIR), "sewing-pattern-generator", "scripts")
TBD = "TBD"


def find_root() -> str:
    """Folder that holds design/: $KITETZU_DESIGN_ROOT, the git top level, or a parent of the cwd."""
    env = os.environ.get("KITETZU_DESIGN_ROOT")
    if env:
        return os.path.abspath(env)
    here = os.getcwd()
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                             cwd=here, check=False).stdout.strip()
        if top and os.path.isdir(os.path.join(top, "design")):
            return top
    except OSError:
        pass
    d = here
    while True:
        if os.path.isdir(os.path.join(d, "design")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    # the skill lives in <root>/.claude/skills/kitetzu-design
    return os.path.dirname(os.path.dirname(os.path.dirname(SKILL_DIR)))


ROOT = find_root()
DESIGN = os.path.join(ROOT, "design")
LIB = os.path.join(DESIGN, "library")
OUT = os.path.join(DESIGN, "out")


def load_yaml(path: str):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def is_tbd(v) -> bool:
    """True for an open value: TBD, empty, None (strings are compared case-insensitively)."""
    if v is None:
        return True
    if isinstance(v, str):
        s = v.strip()
        return s == "" or s.upper().startswith("TBD")
    return False


def count_tbd(obj, path: str = "") -> list[str]:
    """Paths of every open (TBD) value in a nested structure."""
    out: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out += count_tbd(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out += count_tbd(v, f"{path}[{i}]")
    elif isinstance(obj, str) and obj.strip().upper().startswith("TBD"):
        out.append(path)
    return out


def fmt(v, empty: str = "–") -> str:
    if v is None or v == "":
        return empty
    if isinstance(v, bool):
        return "ja" if v else "nein"
    if isinstance(v, (_dt.date, _dt.datetime)):
        return v.isoformat()
    if isinstance(v, float):
        return f"{v:g}"
    if isinstance(v, (list, tuple)):
        return ", ".join(fmt(x) for x in v)
    if isinstance(v, dict):
        return ", ".join(f"{k}: {fmt(x)}" for k, x in v.items())
    return str(v)


def today() -> str:
    return _dt.date.today().isoformat()


def slug(text: str) -> str:
    t = text.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        t = t.replace(a, b)
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:48] or "idee"


@dataclass
class Library:
    brand: dict = field(default_factory=dict)
    materials: dict = field(default_factory=dict)
    trims: dict = field(default_factory=dict)
    colors: dict = field(default_factory=dict)
    sizes: dict = field(default_factory=dict)
    blocks: dict = field(default_factory=dict)
    pom_definitions: dict = field(default_factory=dict)
    stitches: dict = field(default_factory=dict)
    calendar: dict = field(default_factory=dict)

    @classmethod
    def load(cls) -> "Library":
        def opt(name):
            p = os.path.join(LIB, name)
            return load_yaml(p) if os.path.exists(p) else {}
        blocks = opt("blocks.yaml")
        st = opt("stitches.yaml")
        return cls(
            brand=load_yaml(os.path.join(DESIGN, "brand.yaml")) if os.path.exists(os.path.join(DESIGN, "brand.yaml")) else {},
            materials=opt("materials.yaml").get("materials", {}),
            trims=opt("trims.yaml").get("trims", {}),
            colors=opt("colors.yaml").get("colors", {}),
            sizes=opt("sizes.yaml"),
            blocks=blocks.get("blocks", {}),
            pom_definitions=blocks.get("pom_definitions", {}),
            stitches=st,
            calendar=opt("calendar.yaml"),
        )

    def color(self, key) -> dict:
        if is_tbd(key):
            return {"name": TBD, "code": TBD, "hex": "#cccccc", "pantone": TBD}
        c = self.colors.get(key)
        if c is None:
            return {"name": str(key), "code": str(key), "hex": "#cccccc", "pantone": TBD, "_unknown": True}
        return c

    def size_info(self, size: str) -> dict:
        return (self.sizes.get("sizes") or {}).get(size) or {}

    def stitch_name(self, code) -> str:
        return (self.stitches.get("stitches") or {}).get(str(code), "")


# ---------------------------------------------------------------- records (ideas, styles, collections)

def idea_files() -> list[str]:
    return sorted(glob.glob(os.path.join(DESIGN, "ideas", "*", "idea.yaml")))


def style_files() -> list[str]:
    return sorted(glob.glob(os.path.join(DESIGN, "styles", "*", "style.yaml")))


def collection_files() -> list[str]:
    return sorted(glob.glob(os.path.join(DESIGN, "collections", "*.yaml")))


def ref_files() -> list[str]:
    return sorted(glob.glob(os.path.join(LIB, "stil-referenzen", "styles", "*.json")))


def find_record(rid: str) -> tuple[str, str] | None:
    """(kind, path) of an idea, style or collection by id (case-insensitive, idea folder prefix ok)."""
    r = rid.strip().upper()
    for p in idea_files():
        folder = os.path.basename(os.path.dirname(p)).upper()
        if folder == r or folder.startswith(r + "-"):
            return "idea", p
    for p in style_files():
        if os.path.basename(os.path.dirname(p)).upper() == r:
            return "style", p
    for p in collection_files():
        if os.path.splitext(os.path.basename(p))[0].upper() == r:
            return "collection", p
    return None


def load_style(style_id: str) -> tuple[dict, str]:
    rec = find_record(style_id)
    if not rec or rec[0] != "style":
        raise SystemExit(f"Style {style_id!r} nicht gefunden (design/styles/<ID>/style.yaml).")
    return load_yaml(rec[1]), rec[1]


def set_field(path: str, key: str, value: str) -> bool:
    """Change one top-level scalar in a YAML file in place, keeping comments and layout."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    pat = re.compile(rf"^({re.escape(key)}:[ \t]*)([^#\n]*?)([ \t]*(#.*)?)$", re.M)
    if not pat.search(text):
        return False
    text = pat.sub(lambda m: f"{m.group(1)}{value}{m.group(3) or ''}", text, count=1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return True


def add_to_list(path: str, key: str, value: str) -> bool:
    """Append a value to a top-level flow list (`key: [a, b]`) in place; False if absent or already there."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.search(rf"^{re.escape(key)}:[ \t]*\[([^\]\n]*)\]", text, re.M)
    if not m:
        return False
    items = [x.strip() for x in m.group(1).split(",") if x.strip()]
    if value in items:
        return False
    items.append(value)
    text = text[:m.start(1)] + ", ".join(items) + text[m.end(1):]
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return True


def generator_path():
    if GENERATOR_DIR not in sys.path:
        sys.path.insert(0, GENERATOR_DIR)
    return GENERATOR_DIR
