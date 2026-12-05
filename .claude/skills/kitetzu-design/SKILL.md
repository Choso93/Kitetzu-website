---
name: kitetzu-design
description: "KITETZU Design-Studio von der Idee bis zum Lieferanten-Paket. Nutzt die Design-Datenbank in design/ (Marken-DNA, Ideen, Styles, Kollektionen, Stoffe, Zutaten, Farben, Größen, Grundschnitte, 65 Stil-Referenzen), unterstützt die Kreativphase (Ideen, Moodboards, Drop-Planung mit Zeitplan) und erzeugt Schnittmuster (PDF 1:1, DXF-AAMA, gradiert), Tech Pack (PDF + XLSX) und ein Zip für den Supplier. Use when the user wants to brainstorm, design or develop new KITETZU clothing, drops or collections, look up existing ideas or designs, make a moodboard, plan a drop, write a style spec, or create sewing patterns, a tech pack or a factory package. Auch bei neue Idee, Entwurf, Kollektion oder Drop planen, Moodboard, Schnittmuster, Tech Pack, Maßtabelle, an den Lieferanten schicken, Hoodie/T-Shirt/Windbreaker entwerfen."
---

# KITETZU Design-Studio

Drei Phasen, eine Datenbank. Antworte auf Deutsch. Texte, die an den Lieferanten gehen
(Tech Pack, Felder `*_en`, `placement`, `notes`, Konstruktion), schreibst du auf Englisch.

```
Kreativphase                  Entwurf                        Produktion
Ideen-Karten, Moodboard,  →   Style-Spec (style.yaml),   →   Schnittmuster je Größe, Tech Pack
Stil-Referenzen, Drop-Plan    Schnell-Tech-Pack (--quick)    PDF/XLSX, Supplier-Zip
kdb.py                        kdb.py new style / build.py    build.py
```

## Setup (einmal pro Umgebung)

```bash
pip install -r .claude/skills/kitetzu-design/requirements.txt
```
Prüfen: `python3 .claude/skills/kitetzu-design/scripts/kdb.py list styles`. Alle Befehle vom
Repo-Root aus; im Folgenden `kdb` = `python3 .claude/skills/kitetzu-design/scripts/kdb.py`,
`build` = `python3 .claude/skills/kitetzu-design/scripts/build.py`.

## Die Datenbank (`design/`)

| Ort | Inhalt |
|---|---|
| `brand.yaml` | Marken-DNA: Story, Leitplanken, Palette, Drop-Logik. **Vor jeder Kreativrunde lesen.** |
| `ideas/IDEA-nnnn-*/idea.yaml` | Ideen-Karten (+ Bilder/Skizzen im selben Ordner) |
| `styles/<STYLE-ID>/style.yaml` | Style-Spezifikationen (+ `artwork/`) – Grundlage für Schnitt und Tech Pack |
| `collections/*.yaml` | Drops/Kollektionen mit Launch, Limit, Styles |
| `library/` | `blocks.yaml` (Grundschnitte + Maßpunkte + Verarbeitung), `materials.yaml`, `trims.yaml`, `colors.yaml`, `sizes.yaml`, `stitches.yaml`, `calendar.yaml`, `stil-referenzen/` |
| `out/` | Erzeugte Dateien (nicht im Git) |

Befehle: `kdb list ideas|styles|collections|blocks|materials|trims|colors|refs`, `kdb show <ID>`,
`kdb search <wörter>`, `kdb refs <wörter>` / `kdb refs --show <id>`, `kdb brand`, `kdb check [-v]`.
Felder ändern: `kdb set <ID> <feld> <wert>` (behält Kommentare) oder die YAML-Datei direkt bearbeiten.

## Phase 1 – Kreativphase

1. **Kontext laden:** `kdb brand`, `kdb list ideas`, `kdb list styles`, passende Kollektion
   (`kdb show ARC-02`). Erst zeigen, was es schon gibt – keine Dubletten.
2. **Richtungen entwickeln:** 3–5 klar unterschiedliche Ideen, jede mit: Kern (1 Satz), warum
   KITETZU (Bezug zu `brand.yaml`), Grundschnitt aus `library/blocks.yaml` (oder "neuer Grundschnitt
   nötig"), Farben aus `colors.yaml`, 1–2 Stil-Referenzen (`kdb refs streetwear techwear …`,
   Prinzipien und Anti-Patterns nutzen). Methoden und Bewertungsraster:
   `references/kreativphase.md`.
3. **Urheber-/Markenrecht:** Anime-DNA = Haltung, Silhouette, Typo, Details. Niemals fremde Figuren,
   Logos, Namen, Szenen oder Zitate – auch nicht "angelehnt". Bei Zweifel sagen und eine eigene
   Alternative vorschlagen. `ip_check: ok` setzt erst das Team.
4. **Speichern**, was der Nutzer behalten will:
   `kdb new idea "Titel" --desc "…" --why "…" --tags a,b --blocks hoodie-oversize --refs techwear --colors onyx,kitetzu-red --collection ARC-02 --author claude-vorschlag`.
   Bilder des Nutzers in den Ideen-Ordner kopieren und unter `references:` eintragen.
   Status (`raw → explore → shortlist → approved/parked/rejected`) entscheidet der Nutzer.
5. **Moodboard:** `kdb moodboard IDEA-0007` oder `kdb moodboard ARC-02` (alle Ideen mit dieser
   Ziel-Kollektion) → HTML in `design/out/moodboards/`. Bilder werden eingebettet.
6. **Drop planen:** `kdb new collection ARC-02 --name "…" --launch 2027-06-12 --limit 200`, dann
   `kdb plan ARC-02` – Styles, Mengen vs. Limit und Zeitplan rückwärts vom Launch
   (`library/calendar.yaml`). Liegt der Start in der Vergangenheit, offen ansprechen.

## Phase 2 – Entwurf (Style-Spec)

1. `kdb new style --block <block> --collection <C> --name-en "<Name>" --from IDEA-nnnn` legt
   `design/styles/<ID>/style.yaml` an (ID-Schema `KTZ-<Kollektion>-<Typ><nn>`), trägt den Style in
   die Kollektion ein und setzt die Idee auf `approved`.
2. **Eine** Fragerunde für das Wesentliche, jeweils mit Vorschlag als Default: Oberstoff
   (Qualität, g/m²), Colorways, Artwork (Technik, Zone, Größe), Größen, Menge/Größenaufteilung,
   Besonderheiten am Schnitt. Felderklärung: `references/style-spec.md`.
3. Schnittvarianten über `pattern.options` (z. B. `{sleeve_length: long}`, `{hood: false}`,
   `{fit: boxy}`). **Nur Optionen verwenden, die in
   `.claude/skills/sewing-pattern-generator/references/options.md` stehen** – nicht raten.
   Neue Stoffe/Zutaten/Farben zuerst in `library/` anlegen (Status `proposal`).
4. `kdb check <ID>` muss fehlerfrei sein.
5. **Schnell-Vorschau:** `build <ID> --quick` (Sekunden): Maßtabelle + technische Zeichnung +
   Tech-Pack-Entwurf. Zeichnung (`…_flats.png`) ansehen und dem Nutzer zeigen; Maße kommentieren
   (z. B. Brustweite vs. Oversize-Anspruch). Iterieren, bis der Nutzer zufrieden ist.

## Phase 3 – Produktion (Schnittmuster + Supplier-Paket)

1. `build <ID>` (1–2 Min.): erzeugt
   - Schnittmuster aller Größen gradiert ineinander als PDF 1:1 (Standard A0), SVG-Master und
     **DXF-AAMA je Größe** (für CAD/Cutter), Schnittlagebild mit Stoffverbrauch, Prüfbericht;
     Größen außerhalb der Generator-Tabelle (XS, XXL) als eigene Läufe;
   - Tech Pack **PDF** (Übersicht + Zeichnung, Maßtabelle mit Toleranzen, Materialliste je
     Colorway mit Verbrauch, Verarbeitung mit ISO-Stichtypen, Schnittteile, Artwork mit
     Positionsmarkern, Etiketten/Verpackung/Bestellung, Freigabefelder) und **XLSX**;
   - `design/out/<ID>/<ID>_v<version>_supplier-package[-DRAFT].zip` mit README für die Fabrik.
   Optionen: `--sizes`, `--formats a0,a4,dxf`, `--lang de` (Tech Pack deutsch, intern),
   `--no-booklet`, `--final`.
2. **Selbst prüfen, bevor du lieferst:** Zeichnung und `patterns/*/…_preview.png` ansehen (alle
   Teile da, nichts überlappt), `validation_report.md` (alle ✅), Maßtabelle plausibel. Bei
   ❌ (Exit-Code 2) Ursache im Prüfbericht beheben, nie ein fehlerhaftes Paket liefern.
3. **Offene Punkte** (TBD) stehen rot im Tech Pack und in der Konsole. Vor dem Versand:
   `build <ID> --final` (bricht bei offenen Punkten ab) und Checkliste in `references/produktion.md`.
4. Lieferung an den Nutzer: Pfad des Zips, Maßtabelle, offene Punkte, Hinweis "erst Proto in
   der Mustergröße, dann Passform freigeben, dann gradieren". Für die Mail an den Lieferanten
   gibt es eine Vorlage in `references/produktion.md`.
5. Nach Fit-Kommentaren: Werte in `style.yaml` anpassen (`pattern.options`,
   `pattern.construction_mm`, `extra_poms`), `version` erhöhen, Zeile in `revisions` ergänzen,
   neu bauen.

## Grenzen (offen sagen)

- Schnitte kommen aus dem eingebundenen Generator (Grundschnitte T-Shirt, Crewneck, Hoodie,
  Windbreaker; weitere Module wie Jogger/Cargo, Shirt, Jacke, Cap sind im Generator vorhanden,
  aber noch nicht als KITETZU-Grundschnitt angelegt). Sie sind geprüft nähbar, ersetzen aber nicht
  den Blick eines Schnitttechnikers und den Proto.
- Gradierung folgt Körpermaßtabellen (`library/sizes.yaml`); die Längen gradieren dadurch wenig.
  Mit dem Lieferanten abstimmen und bei Bedarf pro Style anpassen.
- Die technische Zeichnung ist aus dem Schnitt abgeleitet und schlicht. Eigene Zeichnungen:
  `flats: {image: artwork/flat.png}` im Style setzen.
- DXF ist AAMA-Layer, mm, 1:1 – ob das CAD des Lieferanten es direkt liest, vorher klären.
- Stoff-, Farb- und Zutatenangaben in `library/` sind Vorschläge (`status: proposal`), bis der
  Lieferant sie bestätigt.

## Dateien

- `scripts/kdb.py` – Datenbank, Kreativ-Werkzeuge, Moodboard, Drop-Plan, Prüfung
- `scripts/build.py` – Supplier-Paket; `scripts/patterns.py` – Generator-Anbindung, Maßtabelle,
  Zeichnung; `scripts/techpack.py` – PDF/XLSX; `scripts/common.py` – Pfade, Laden
- `references/kreativphase.md`, `references/style-spec.md`, `references/produktion.md`
- Schnitt-Generator: `.claude/skills/sewing-pattern-generator/` (MIT, siehe `VENDORED.md`)
