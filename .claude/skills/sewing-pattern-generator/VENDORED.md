# Vendored: sewing-pattern-generator

- Upstream: https://github.com/JRuiter/sewing-pattern-generator
- Commit: `7fff391613c44bc0169dfa30bcd776813e9f6b5a` (2026-11-10)
- Licence: MIT (see `LICENSE`, copyright JRuiter); fonts: DejaVu (see `assets/fonts/DejaVu-LICENSE.txt`)
- Taken: `SKILL.md`, `README*.md`, `LICENSE`, `requirements.txt`, `assets/`, `references/`, `scripts/`
- Left out: `examples/` (≈ 40 MB sample output), `.github/`, `.pre-commit-config.yaml`
- Local changes: none. The Kitetzu design skill (`../kitetzu-design`) calls `scripts/generate.py`
  through its Python API (`generate.run`) and does not modify it.

Checked before vendoring: no network access, no `eval`/`exec`; the only subprocess call is
`pdftoppm` in `booklet_pages.py` (argument list, no shell); `measure_files._eval` is an
AST-based arithmetic evaluator.

To update: compare upstream with this copy, review the diff, copy the same folders again and
update the commit above.
