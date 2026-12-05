# KITETZU Design-Datenbank

Ideen, Entwürfe und Produktionsdaten für neue KITETZU-Teile. Wird vom Claude-Skill
`kitetzu-design` (`.claude/skills/kitetzu-design/`) gelesen und geschrieben – einfach im Chat
sagen, was ihr vorhabt ("neue Idee für ARC 02", "Tech Pack für den Hoodie", "Schnittmuster an den
Lieferanten").

| Ordner/Datei | Inhalt |
|---|---|
| `brand.yaml` | Marken-DNA (Story, Leitplanken, Palette, Drop-Logik) |
| `ideas/` | Ideen-Karten, ein Ordner pro Idee (`idea.yaml` + Bilder/Skizzen) |
| `styles/` | Style-Spezifikationen, ein Ordner pro Style (`style.yaml` + `artwork/`) |
| `collections/` | Drops und Kollektionen (Launch, Limit, Styles) |
| `library/` | Grundschnitte, Stoffe, Zutaten, Farben, Größen, Stichtypen, Zeitplan, Stil-Referenzen |
| `out/` | erzeugte Moodboards, Tech Packs, Schnittmuster, Zips (nicht im Git) |

Was schon drin ist:
- die drei bestehenden Teile (ARC 01 Windbreaker, DROP 1 Hoodie, Oversize-Shirt) – **nur mit den
  Angaben von der Website**; offene Punkte sind als `TBD` markiert und unter `open_questions`
  notiert. Bitte mit euren Produktionsdaten ergänzen.
- 5 Start-Ideen aus der Marken-DNA (`author: claude-vorschlag`, Status `raw`) – zum Bewerten,
  Verwerfen oder Weiterentwickeln.
- 4 Grundschnitte (Oversize-Tee, -Crewneck, -Hoodie, -Windbreaker) mit Maßpunkten und
  Standard-Verarbeitung.
- 65 Mode-Stil-Referenzen (Streetwear, Techwear, Ura-Harajuku, Japanese Avant-garde …) aus
  design-ontology (CC BY 4.0, siehe `library/stil-referenzen/QUELLE.md`).
- Stoffe, Zutaten, Farben und Größen als **Vorschläge** (`status: proposal`) – mit eurem
  Lieferanten abgleichen.

Direkt im Terminal (vom Repo-Root):

```bash
pip install -r .claude/skills/kitetzu-design/requirements.txt   # einmal
python3 .claude/skills/kitetzu-design/scripts/kdb.py list ideas
python3 .claude/skills/kitetzu-design/scripts/kdb.py search reflective
python3 .claude/skills/kitetzu-design/scripts/kdb.py moodboard IDEA-0001
python3 .claude/skills/kitetzu-design/scripts/build.py KTZ-D01-HD01 --quick
python3 .claude/skills/kitetzu-design/scripts/build.py KTZ-D01-HD01
```
