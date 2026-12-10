# CLAUDE.md – Revit-Tools (pyRevit-Erweiterung)

## Projektkontext

Dieses Repository enthält eigene Revit-Knöpfe als **pyRevit-Erweiterung**. Ziel ist, die Knöpfe zentral über Git zu verwalten und an Kolleg:innen zu verteilen, die sie über pyRevit installieren und aktualisieren.

Die Knöpfe werden von Revit-Anwender:innen selbst programmiert. Antworte auf Deutsch. Persönliche Hinweise der jeweiligen Person (Vorkenntnisse, lokale Pfade) stehen in einer eigenen `CLAUDE.local.md`, die nicht ins Repo hochgeladen wird.

## Ordnerstruktur

Der Repo-Ordner ist selbst der `.extension`-Ordner. Die Erweiterung heißt **TimplaTools**, der lokale Ordner also `TimplaTools.extension` (empfohlen: `C:\RevitTools\TimplaTools.extension`). In pyRevit wird unter „Custom Extension Directories“ der **übergeordnete** Ordner eingetragen (z. B. `C:\RevitTools`), nicht der `.extension`-Ordner selbst. Die Struktur folgt den pyRevit-Konventionen:

```
TimplaTools.extension/     ← Repo-Wurzel
  CLAUDE.md
  CLAUDE.local.md          ← persönlich, nicht im Repo
  README.md
  .gitignore               ← Python-Vorlage (filtert __pycache__, *.pyc)
  <Reiter>.tab/
    <Gruppe>.panel/
      <Knopf>.pushbutton/
        script.py
        icon.png           ← optional
```

Neue Knöpfe werden als neuer `<Knopf>.pushbutton`-Ordner im passenden `.panel`-Ordner angelegt. Bestehende Knöpfe bleiben dabei unverändert. Die Ordnernamen bestimmen, wie Reiter, Gruppen und Knöpfe in Revit heißen.

## Technische Hinweise

- pyRevit führt Skripte standardmäßig mit **IronPython 2.7** aus. Neuer Code muss dazu kompatibel sein (keine f-Strings, kein `print()` mit Python-3-Sonderfunktionen usw.), es sei denn, ein Skript beginnt ausdrücklich mit `#! python3`.
- Für Dialoge `from pyrevit import forms` verwenden (z. B. `forms.alert(...)`).
- Claude Code kann Revit nicht starten. Jede Änderung muss in Revit getestet werden: pyRevit-Reiter → „Reload“, dann den Knopf ausprobieren. Weise nach jeder Code-Änderung darauf hin.
- Den Ordner eines Knopfs findet man in Revit per **Alt + Klick** auf den Knopf.

## Regeln für die Arbeit in diesem Repo

- **Knöpfe universell bauen:** Jeder Knopf muss auch mit fremden Familien und in anderen Fachbereichen funktionieren (z. B. Architektur mit Türen, Möbeln). TGA-Besonderheiten (tp-TGA_Gewerk, tp_TGA_-Typnamen, Filter wie tp_Standard) nur als Zusatz nutzen, mit sinnvollem Rückfall (z. B. Gruppierung nach Revit-Kategorie).
- **Einheitliches Aussehen:** Alle Fenster und Dialoge über `lib\tp_ui.py` (Firmenfarben Petrol #152E32 / Grün #62DE3A, Logo `lib\tp_logo.png` klein im Kopf, unten rechts fast transparent „created by Dunial · v<Version>“). Jeder Knopf hat oben `VERSION = u"x.y"` und `ui = Tool(u"<Name>", VERSION)`; Dialoge über `ui.alert`, `ui.command_switch`, `ui.select_from_list`, `ui.ask_for_string` statt `forms.…` (nur `forms.pick_folder` und `forms.ProgressBar` bleiben). Bei Änderungen an einem Knopf die Version erhöhen.
- **Keine Revit-Modelle oder Familien** (`.rvt`, `.rfa`) ins Repo aufnehmen. Dynamo-Skripte (`.dyn`) sind erlaubt.
- **Keine Zugangsdaten, Tokens, Passwörter, Server-Pfade oder internen Projektdaten** in Code oder Commits schreiben.
- Commit-Nachrichten kurz und auf Deutsch, z. B. „Knopf für Rohrbeschriftung ergänzt“.
- Vor einem Push zeigen, welche Dateien sich geändert haben, und bestätigen lassen.
- **Diese Datei aktuell halten:** Wenn sich Stand, Pfade, Namen, Regeln oder offene Punkte ändern, die Abschnitte „Aktueller Stand“ und „Offene Punkte“ im selben Zug anpassen (mit Datum) und erledigte Punkte entfernen. Persönliches gehört in `CLAUDE.local.md`, nicht hierher.
- Den lokalen Repo-Ordner nicht in einen OneDrive- oder SharePoint-synchronisierten Pfad verschieben (verträgt sich nicht mit dem `.git`-Ordner).
- Sobald der Branch-Schutz aktiv ist: **keine direkten Pushes auf `main`**. Änderungen über einen eigenen Branch und Pull Request, der von der jeweils anderen entwickelnden Person freigegeben wird (Vier-Augen-Prinzip). Den `release`-Branch (falls eingerichtet) nur nach Freigabe aktualisieren.

## Geplante Struktur auf GitHub

- Das Repo liegt in einer **GitHub-Organisation**, die der Firma gehört, nicht in einem Personen-Account. Eine Organisation hat keinen eigenen Login; sie gehört Personen-Accounts mit der Rolle „Owner“.
- **Owner:** IT-Chef und einer der beiden Entwickler (jeweils mit eigenem Account, kein geteiltes Passwort).
- **Entwickler mit Schreibrechten:** zwei Personen (beide mit Claude-Lizenz). Weitere Personen nur nach Absprache.
- **Alle anderen Kolleg:innen:** kein GitHub-Account. Sie bekommen die Knöpfe nur lesend über pyRevit, entweder mit einem Fine-grained Token (nur Lesezugriff auf dieses Repo) oder über ein schreibgeschütztes Netzlaufwerk, das die IT aus GitHub befüllt.
- Installation bei Nutzer:innen (Beispiel):
  `pyrevit extend ui <Name> <Repo-URL> --branch=main` (bei privatem Repo zusätzlich `--username=... --password=<Lese-Token>`)
- Updates bei Nutzer:innen über den Update-Knopf in pyRevit oder `pyrevit extensions update <Name>`.
- Geplant: Branch-Schutz auf `main` (keine direkten Pushes, Pull Request mit Freigabe, kein Force-Push, nicht löschbar), `CODEOWNERS`-Datei, getrennter `release`-Branch für die stabile Version.
- Hinweis: Branch-Schutz bei privaten Repos erfordert nach bisherigem Stand einen kostenpflichtigen GitHub-Tarif (GitHub Team). Aktuelle Konditionen auf github.com prüfen.

## Aktueller Stand (25.11.2026)

- GitHub-Organisation **Timpla-Revit-Tools** (umbenannt von „Test-Revit-Tools“), Repo **pyRevit**: `https://github.com/Timpla-Revit-Tools/pyRevit.git`. Das Repo enthält README und Python-`.gitignore`. Die lokale Kopie zeigt bereits auf die neue Adresse.
- Seit 25.11.2026 ist das Repo **privat** (ohne Anmeldung nicht mehr abrufbar, geprüft).
- Das Repo ist lokal unter `C:\RevitTools\TimplaTools.extension` geklont (außerhalb von OneDrive).
- `CLAUDE.md` ist im Repo, `CLAUDE.local.md` steht in der `.gitignore` und bleibt lokal.
- 25.11.2026: In pyRevit ist `C:\RevitTools` als „Custom Extension Directory“ eingetragen; beide Knöpfe laufen aus dem Repo-Ordner (getestet). Knöpfe, `CLAUDE.md` und `.gitignore` sind committet und auf GitHub hochgeladen (Commit „Knöpfe PDF-Export und Familie ersetzen ergänzt“).
- Seit 25.11.2026 liegen die Knöpfe im Repo (verschoben aus dem früheren Ordner `timpla.extension`; dort gibt es keine Kopie mehr). Seit 25.11.2026 (Nutzerwunsch) stehen alle Knöpfe in einer Gruppe: `timpla.tab\TGA.panel` mit `FamilieErsetzen`, `LegendeErstellen` (eigenes Symbol `icon.png`) und `PDFExport`; Reihenfolge über `TGA.panel\bundle.yaml`. Die alten Gruppen `Familien`, `Legende` und `Export` gibt es nicht mehr. **Das Repo ist ab jetzt die einzige gültige Version der Knöpfe.** Die MCP-Brücke (`revit-mcp-python.extension`) ist ein Fremdprojekt und gehört nicht ins Repo.
- 25.11.2026: `FamilieErsetzen` überarbeitet (committet und gepusht als „Knöpfe in Gruppe TGA, Legende erstellen ergänzt“; vom Nutzer in Revit getestet, funktioniert): Bereich wählbar (aktive Ansicht oder gesamtes Projekt), beide Auswahllisten zeigen nur Typen, die im Projekt platziert sind, in einem eigenen Auswahlfenster (Suchfeld, grau hinterlegte Überschriften je Gewerk: SAN, HZG, RLT, ELT, unten „Sonstige“; Gewerk aus `tp-TGA_Gewerk`, sonst aus dem Typnamen). Überschriften per Klick auf- und zuklappbar (plus „Alle auf-/zuklappen“). Angezeigt wird standardmäßig der Typname ab Position 4 (Bauteil_Hersteller_Medium), per Häkchen „Vollständige Typnamen anzeigen“ der ganze Name (Einstellung wird gemerkt); der Familienname nur bei gleichen Typnamen. Keine Trennung nach ARC/TGA (bewusst weggelassen). 10.12.2026 (Nutzerwunsch, committet am 10.12.2026 als 7693e72, noch nicht gepusht, Oberfläche noch nicht vom Nutzer getestet): beide Auswahllisten in einem Fenster (Liste 1 | Draufsicht 1 ‖ Liste 2 | Draufsicht 2). Die Draufsicht wird selbst aus der Geometrie eines platzierten Exemplars gezeichnet, immer schattiert (Flächen trianguliert, Materialfarbe, Licht schräg, dünne Kanten ohne weiche Facettenkanten, Nähte zwischen Dreiecken per Umrandung in Flächenfarbe geschlossen; Drahtmodell auf Nutzerwunsch wieder entfernt), je Seite vier gleich große Ansichten im Quadrat (Draufsicht, vorne, links, rechts, in Familienkoordinaten); der Ursprung ist ein räumlicher Punkt und wird in allen vier Ansichten gleichzeitig angezeigt. Darunter überlagerte Vorschau (4 Ansichten nebeneinander, blau = bisher, orange = neu, Ursprünge aufeinander) mit Drehknöpfen für das neue Bauteil (Winkel frei, ↺/↻ in Draufsicht, vorne, rechts); die Drehung gilt in Koordinaten des bisherigen Bauteils und wird beim Ersetzen je Exemplar über dessen Lage angewendet (Bogen in der Wand wird genauso gedreht wie auf dem Boden); nicht möglich → Exemplar zurückgerollt und gelistet. Test per Revit-Connector (zurückgenommen): Edelstahl-Bogen → T-Stück mit Draufsicht +90°, auf dem Boden und gekippt (Wand): Ergebnis = Vorschau, 0,00 mm / 0,00°. Danach (Nutzerwunsch): In der Vorschau bleibt Bauteil 1 beim Drehen stehen (Ausschnitt wird nicht neu eingepasst), Texte gekürzt, Oberfläche als Karten „Bisher“ ➜ „Neu“ + „Vorschau“ (Hilfen `heading`, `small_button`, `card`). 10.12.2026: Alle drei Knöpfe auf Firmen-Look umgestellt (`lib\tp_ui.py`, Versionen: Familie ersetzen 2.0, Legende erstellen 1.1, PDF-Export 1.0; Hover-Texte auf einen Satz gekürzt). Fenster-Bedienung noch nicht vom Nutzer getestet. Hinweis: Nach vielen Connector-Tests hängt der pyRevit-Reload minutenlang, dann Revit neu starten. Gekippte Exemplare (z. B. T-Stück flach in der Wand): Typwechsel behält die Lage; beim Neusetzen wird die räumliche Ausrichtung übernommen, lässt Revit sie nicht zu (z. B. ebenenbasierte Familie), wird das Exemplar zurückgerollt und gelistet; „Höhe angleichen“ (Standard an) gilt entlang der Bauteil-z-Achse. Test per Revit-Connector: gekipptes T-Stück → Bogen 0,00 mm / 0,00°, → Bodenablauf korrekt abgelehnt (zurückgenommen); Überschriften: Gewerk, sonst Revit-Kategorie (universell, auch Architektur) (Familienkoordinaten, inkl. verschachtelter Unterfamilien, sonst 2D-Symbollinien aus einem Grundriss); Fangpunkte: Einfügepunkt, Anschlüsse, Kreismittelpunkte, Eckpunkte; Mausrad Zoom, rechte Maustaste verschieben. Beim Ersetzen werden die gewählten Ursprünge aufeinandergelegt (x/y, Höhe optional per Häkchen); liegt ein Exemplar danach mehr als 1 mm daneben, wird es zurückgerollt und gelistet. Test per Revit-Connector (Urinal-VW-Element → Bodenablauf, Anschluss auf Anschluss: 0,00 mm, zurückgenommen).
- 25.11.2026: Neuer Knopf `LegendeErstellen` (in `TGA.panel`; committet und gepusht; Probeläufe per Revit-Connector erfolgreich, Feinschliff „später“ laut Nutzer): erstellt aus der aktiven Ansicht die Legende „tp_Legende <Ansicht>“ mit 3D-Isometrie-Bildern (je Medium ein gerades Leitungsstück in Filterfarbe, je Typ ein Einbauteil vom Filter `tp_Standard`), Kurzname daneben, gruppiert nach Gewerk. Echte Legendenbauteile können keine Isometrie, daher Bilder (Momentaufnahme, bei Änderungen neu erzeugen). Braucht mindestens eine vorhandene Legende im Projekt zum Duplizieren. Überarbeitet nach erstem Test (Revit hing): Hilfs-3D-Ansichten blenden nur Kategorien und Nachbarn im Schnittbereich aus (statt jedes Element), Darstellung „Einfarbig“ für die Filterfarben, „Importe in Familien“ bleibt sichtbar, Ausschnitt aus den echten Körpern, ein einziger Bildexport, Raster mit Überschriften je Gewerk; eine vorhandene Legende wird inhaltlich neu aufgebaut. Probelauf in der Bibliothek (Ebene 0, zurückgenommen): 43 Zeilen in ca. 7 s. Beschriftung ohne den Zusatz „_Medienlos“. Läuft ein Gewerk in die nächste Spalte weiter, wird die Überschrift nicht wiederholt. 10.12.2026 (Nutzerwunsch, committet am 10.12.2026 als 7693e72, noch nicht gepusht, Test per Revit-Connector an „tp_Legende Ebene 0“ auf 1:100 und 1:20 ohne Abweichung, zurückgenommen): Maßstabswechsel. Bilder und Linien sind Modellgröße, Texte Plangröße, deshalb verrutscht beim reinen Umstellen alles. Lösung (Hilfen in `lib\tp_legende_massstab.py`): Knopf in der `tp_Legende …` starten und Maßstab wählen (oder nach Änderung von Hand den Knopf drücken), dann wird die Legende wie eine normale Ansicht einheitlich kleiner/größer: Bilder, Linien und Abstände bleiben in Modellgröße, die Texte bekommen einen Texttyp „<Basistyp> (tp_Legende 1-<Maßstab>)“ mit Schrift × Aufbau-Maßstab/Maßstab (Nutzerentscheidung 10.12.2026: „Alles kleiner, Text auch“, also 1:100 → 2 mm, 1:200 → 1 mm). Aufbau-Maßstab per Extensible Storage an der Legende; ältere Legenden: aus der Bildgröße erkannt. Getestet per Revit-Connector (1:100, 1:200, zurück 1:50, Legende und Plan „01 - Legende-Test“), zurückgenommen. Erste Variante (Texte fest, Bilder umrechnen) verworfen: Legende blieb auf dem Plan gleich groß. Ein automatischer Hintergrund-Updater (`startup.py`) wurde wieder entfernt: Revit stürzte beim pyRevit-Reload ab, und der Nutzer will eine einfache Lösung ohne Hintergrunddienst für alle Kolleg:innen (10.12.2026). Verworfen: Inhalt als Beschriftungsfamilie (Rasterbilder in Beschriftungsfamilien stellt Revit fehlerhaft dar). Auswahl (Nutzerwunsch 25.11.2026): graue Bauteile = Familien, die der Filter `tp_Standard` erfasst und kein Medien-Filter einfärbt (ohne Formteile), unterteilt je Gewerk mit einheitlich neutralen Überschriften „<Gewerk> Leitungen / Zubehör / Installationen / Geräte“ (Zubehör = Rohr-/Luftkanalzubehör, Installationen = Sanitärinstallationen). **Die Projektfilter werden nur gelesen, nie verändert** (tp_Standard ist identisch mit Britz geprüft).
- Die Test-Organisation wird direkt zur echten Firmen-Organisation (umbenannt und Repo privat: erledigt; noch offen: Firmen-Nutzungsbedingungen durch die IT akzeptieren lassen, IT-Chef als Owner einladen).
- 25.11.2026: Entschieden: Der IT-Chef wird **Owner** (keine zusätzliche Billing-Manager-Rolle nötig) und übernimmt Budget, Buchung von GitHub Team und Abrechnung. Namen und Rollen stehen in der `README.md`.
- 25.11.2026: `README.md` als kurze Einweisung neu geschrieben, auf Nutzerwunsch bewusst schlank: nur Personen-Tabelle, Knöpfe, Ablauf (Vier-Augen-Prinzip) und Regeln. Weitere Abschnitte (Einrichtung, Installation, Aufbau) nur auf Wunsch ergänzen. Committet und gepusht (Stand 03.12.2026: lokales Repo sauber, letzter Commit „README ergänzt“). Bei neuen oder geänderten Knöpfen die Liste in der README mitpflegen.

## Offene Punkte

- Freigabe und Vorgaben der IT für GitHub einholen (gibt es schon eine eigene Git-Plattform?).
- `LegendeErstellen` feinschleifen (später, laut Nutzer).
- Kollegen einladen, Branch-Schutz und `CODEOWNERS` einrichten, Ablauf mit Pull Request testen.
- Verteilung an Nutzer:innen testen (Lese-Token oder Netzlaufwerk).
