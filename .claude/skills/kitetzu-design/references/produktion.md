# Produktion – vom Tech Pack zur Ware

## Checkliste vor dem Versand (`build.py <ID> --final` muss durchlaufen)

- [ ] `kdb check <ID>` fehlerfrei, keine TBD im Style und in den verwendeten Library-Einträgen
- [ ] Oberstoff: Qualität, Zusammensetzung, g/m², Breite, Finish; Muster/Swatch beim Lieferanten?
- [ ] Farben: Pantone/TCX je Colorway; Lab-Dips angefordert
- [ ] Artwork: Datei als Vektor (AI/PDF/SVG) im Style-Ordner, Größe in cm, Position (Zone + Abstand),
      Technik, Farben; Strike-off angefordert
- [ ] Maßtabelle plausibel (Oversize-Weite, Längen), Mustergröße markiert
- [ ] Etiketten: Faserzusammensetzung nach EU-Textilkennzeichnungsverordnung 1007/2011,
      Pflegesymbole (ISO 3758), Herkunftsland, Herstellerangaben (Name/Adresse von KITETZU als
      Inverkehrbringer, vgl. EU-Produktsicherheitsverordnung 2023/988) – rechtlich prüfen lassen
- [ ] Bestellung: Menge, Größenaufteilung je Colorway, Ziel-FOB, Ex-Factory-Datum, Lieferbedingung
- [ ] Prüfbericht des Schnitts: alle ✅; Vorschau angesehen
- [ ] Version und `revisions` aktuell; Zip-Name ohne `-DRAFT`

## Musterrunden

| Muster | Zweck | Freigabe durch KITETZU |
|---|---|---|
| Proto | erste Umsetzung in Mustergröße, Ersatzstoff ok | Optik, Proportion, Verarbeitung |
| Fit-Sample | Passform in Originalstoff | Maße gegen Tabelle, Tragetest, Fotos |
| Lab-Dip / Strike-off | Farbe / Druck auf Originalstoff | Farbe unter Tageslicht D65, Waschtest |
| SMS / Pre-Production | Serienreife in allen Details | finale Freigabe, unterschriebenes Tech Pack |
| Top of Production (TOP) | erste Teile aus der Serie | Stichprobe vor Versand |

Fit-Kommentare: In der XLSX (Blatt "Measurements") Spalte "Ist" und "Kommentar" ergänzen, Fotos
mit Maßband. Änderungen in `style.yaml` übernehmen → `version` +1 → `build.py` → neues Paket.

## Zeitplan

`kdb plan <Kollektion>` rechnet die Meilensteine aus `library/calendar.yaml` rückwärts vom Launch.
Vorlaufzeiten mit dem Lieferanten abgleichen und dort anpassen.

## Mail-Vorlage an den Lieferanten (englisch)

```
Subject: KITETZU <STYLE-ID> <name> – tech pack v<version> for proto

Hi <name>,

please find attached the tech pack and patterns for <STYLE-ID> <name> (version <version>):
- Tech pack (PDF) and editable tables (XLSX)
- Graded patterns S–XL: PDF 1:1 (A0) and DXF-AAMA per size, seam allowances included
- Artwork files

Next step: one proto in size <base size> in <fabric or substitute>, colour <colourway>.
Please confirm fabric availability, price (FOB) and the proto date.
Points still marked TBD in the tech pack will follow; please do not start bulk production
before the pre-production sample is approved.

Thank you,
<name> – KITETZU
```
