# Style-Spezifikation (`design/styles/<ID>/style.yaml`)

`TBD` (oder leer) = offen. Offene Werte erscheinen rot im Tech Pack; `build.py --final` bricht ab.
Lieferantentaugliche Felder auf Englisch.

| Feld | Bedeutung |
|---|---|
| `id` | `KTZ-<Kollektion>-<Typ><nn>`, z. B. `KTZ-A02-HD01` (Typ: TS, CN, HD, ZH, WB, PT …) |
| `name_en` / `name_de` | Name für Lieferant / intern |
| `collection` | ID aus `design/collections/` |
| `status` | `idea → concept → design → techpack → proto → fit → sms → bulk → released` (oder `dropped`) |
| `version` | bei jeder Änderung nach Versand an den Lieferanten erhöhen, Eintrag in `revisions` |
| `source_ideas` | Ideen-Karten, aus denen der Style entstand |
| `description_de` / `description_en` | intern / Tech Pack |
| `block` | Grundschnitt aus `library/blocks.yaml` |
| `pattern.sizes` | Größen aus `library/sizes.yaml` (XS–XXL) |
| `pattern.base_size` | Mustergröße (Proto, Zeichnung, Verbrauch) |
| `pattern.formats` | `a0`, `a1`, `a4`, `letter`, `roll610` (beliebige Breite), `dxf`, `projector` |
| `pattern.options` | Generator-Optionen, überschreiben den Block (siehe `sewing-pattern-generator/references/options.md`), z. B. `{sleeve_length: long, fit: boxy, kangaroo: false}` |
| `pattern.construction_mm` | einzelne Konstruktionswerte in mm (Namen stehen im Prüfbericht), z. B. `{chest_width: 1400}` |
| `colorways[]` | `code`, `name`, `parts` (Teil → Farb-Key aus `colors.yaml`, z. B. `{body: onyx, rib: onyx, zip: onyx}`) |
| `bom[]` | `material:` (materials.yaml) **oder** `trim:` (trims.yaml); `placement`, `qty`, `color_part` (Teil aus den Colorways). Erster Stoff = Oberstoff (Verbrauch aus dem Schnittlagebild) |
| `artwork[]` | `id` (A1 …), `name`, `technique`, `zone`, `offset_cm: {from_hps, from_cf}` (+ = Trägers linke Seite), `size_cm`, `colors`, `file` (relativ zum Style-Ordner, PNG/JPG wird im Tech Pack gezeigt), `notes` |
| `construction_extra[]` | zusätzliche Arbeitsgänge `{operation, stitch, note}` (Stichtypen: `library/stitches.yaml`) |
| `labels_packaging` | `care_instructions`, `country_of_origin`, `folding` |
| `order` | `quantity_total`, `size_split` (`{S: 30, …}` oder je Colorway `{ONX: {S: 10, …}}`), `target_fob_eur`, `retail_eur` (intern, nicht im Tech Pack), `ex_factory`, `supplier` |
| `extra_poms[]` | zusätzliche Maße `{code, name, how, tol, values: {S: …, M: …}}`, z. B. Schulterbreite nach Proto |
| `flats` | `{image: artwork/flat.png}` ersetzt die automatische Zeichnung |
| `open_questions` | interne Notizen (Deutsch), nicht im Tech Pack |
| `revisions[]` | `{version, date, note}` |

**Zonen für Artwork:** `chest_left`, `chest_right`, `chest_center`, `hem_front`, `back_center`,
`back_yoke`, `back_hem`, `sleeve_left`, `sleeve_right`, `hood`. Ohne `offset_cm` gelten
Standardwerte (z. B. Brust links: 18 cm unter HPS, 10 cm neben der vorderen Mitte).

**Maßpunkte (POM)** kommen aus dem Schnitt (Block-Feld `poms`, Definition `pom_definitions`):
A ½ Brust, B Länge ab HPS, C ½ Saum, D Ärmellänge, E ½ Oberarm, F ½ Ärmelöffnung,
G Halsnaht, H Kapuzenhöhe, J Reißverschlusslänge. Toleranzen: `library/sizes.yaml`.
