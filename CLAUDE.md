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

## Aktueller Stand (10.12.2026)

### Repo und GitHub

- GitHub-Organisation **Timpla-Revit-Tools**, Repo **pyRevit** (privat): `https://github.com/Timpla-Revit-Tools/pyRevit.git`. Lokal geklont unter `C:\RevitTools\TimplaTools.extension` (außerhalb von OneDrive). In pyRevit ist `C:\RevitTools` als „Custom Extension Directory“ eingetragen.
- **Das Repo ist die einzige gültige Version der Knöpfe.** Alle Knöpfe stehen in `timpla.tab\TGA.panel` (Reihenfolge über `TGA.panel\bundle.yaml`). Die MCP-Brücke (`revit-mcp-python.extension`) ist ein Fremdprojekt und gehört nicht ins Repo.
- `CLAUDE.local.md` steht in der `.gitignore` und bleibt lokal. Die Python-`.gitignore` schließt `lib/` aus; unser `/lib/` ist per `!/lib/` ausdrücklich aufgenommen (sonst fehlen bei Kolleg:innen die Hilfen und die Knöpfe stürzen ab).
- Letzter Push 10.12.2026: Commit „Familie ersetzen 2.0, Firmen-Look für alle Knöpfe“ (`c479464`) auf `main`. Commit-Beschreibungen kurz halten: Titel plus wenige Stichpunkte, was angepasst wurde (Nutzerwunsch 10.12.2026).
- Rollen: IT-Chef wird **Owner** und übernimmt Budget, Buchung von GitHub Team und Abrechnung (entschieden 25.11.2026). Namen und Rollen stehen in der `README.md`. Die Test-Organisation wird direkt zur Firmen-Organisation (umbenannt und privat: erledigt). Der zweite Entwickler ist der Organisation beigetreten (10.12.2026).
- Benachrichtigungen: Ein Push auf GitHub löst bei niemandem eine Benachrichtigung aus. Pull Requests nur bei „Watch“ oder als angefragte:r Reviewer:in.
- `README.md` ist bewusst schlank (Personen, Knopf-Tabelle mit Version, Ablauf, Regeln). Bei neuen oder geänderten Knöpfen die Tabelle mitpflegen.

### Gemeinsame Hilfen (`lib\`)

- `tp_ui.py`: Firmen-Look für alle Fenster und Dialoge (Petrol #152E32, Grün #62DE3A, weiße Karten auf hellem Grund, eigene Knopf-Vorlage mit abgerundeten Ecken, auch gesperrt in Farbe), Logo `tp_logo.png` klein im Kopf (aus der Firmenfolie ausgeschnitten), unten rechts fast transparent „created by Dunial · v<Version>“. Dialoge: `ui.alert`, `ui.command_switch`, `ui.ask_for_one_item`, `ui.select_from_list`, `ui.ask_for_string`.
- `tp_legende_massstab.py`: Maßstabswechsel der Legenden (siehe unten).
- Jeder Knopf hängt den `lib`-Ordner selbst an `sys.path` (pyRevit erkennt einen neuen `lib`-Ordner sonst erst nach einem Revit-Neustart).

### Knöpfe

- **Familie ersetzen 2.1** (Stand 10.12.2026, vom Nutzer in der Oberfläche angesehen, Ersetzen noch nicht vom Nutzer getestet):
  - 2.1: Ansichten passen immer auf die sichtbare Geometrie ein (nicht mehr auf Fangpunkte/Familienursprung; getestet: alle 776 Ansichten randgenau). Verschieben mit gedrücktem Mausrad (rechte Maustaste geht weiter), Zoom mit Mausrad drehen.
  - Bereich wählen (aktive Ansicht oder Projekt), dann ein Fenster: Karte „Bisher“ ➜ Karte „Neu“ (je Liste + vier schattierte Ansichten im Quadrat: Draufsicht, vorne, links, rechts), darunter „Vorschau“ mit beiden Bauteilen übereinander (Petrol = bisher, Grün = neu).
  - Listen: nur im Projekt platzierte Typen, Suchfeld, aufklappbare Überschriften je Gewerk (`tp-TGA_Gewerk`, sonst Typname), sonst Revit-Kategorie (universell, auch Architektur). Standard Kurzname ab Position 4, Häkchen „Volle Typnamen“ (gemerkt).
  - Ansichten: aus der Geometrie eines platzierten Exemplars in Familienkoordinaten (inkl. verschachtelter Unterfamilien, sonst 2D-Symbollinien), schattiert mit Materialfarbe und dünnen Kanten (weiche Facettenkanten ausgeblendet, Nähte geschlossen). Drahtmodell wurde auf Nutzerwunsch wieder entfernt.
  - Ursprung: Klick auf einen Fangpunkt (Einfügepunkt, Anschluss, Kreismittelpunkt, Eckpunkt), räumlicher Punkt, in allen vier Ansichten gleichzeitig angezeigt.
  - Vorschau: Bauteil 1 bleibt stehen, Bauteil 2 lässt sich um den Ursprung drehen (Winkel frei, ↺/↻ in Draufsicht, vorne, rechts). Die Drehung gilt relativ zu Bauteil 1 und wird beim Ersetzen je Exemplar über dessen Lage angewendet (Bogen in der Wand genauso wie auf dem Boden).
  - Ersetzen: Typwechsel, sonst Neusetzen mit räumlicher Ausrichtung des alten Exemplars (auch gekippt); danach Drehung und Ursprünge aufeinander („Höhe angleichen“, Standard an, entlang der Bauteil-z-Achse). Was Revit nicht zulässt oder > 1 mm / 0,5° abweicht, wird zurückgerollt und im Bericht gelistet. Ungültige Bemaßungen werden gelöscht und gelistet.
  - Tests per Revit-Connector (alle zurückgenommen): Urinal → Bodenablauf 0,00 mm; gekipptes T-Stück → Bogen 0,00 mm / 0,00°, → Bodenablauf korrekt abgelehnt; Edelstahl-Bogen → T-Stück mit +90° auf dem Boden und in der Wand: Ergebnis = Vorschau.
- **Legende erstellen 1.1** (Probeläufe per Revit-Connector erfolgreich, Feinschliff „später“ laut Nutzer):
  - Erstellt aus der aktiven Ansicht die Legende „tp_Legende <Ansicht>“ mit 3D-Isometrie-Bildern (je Medium ein gerades Leitungsstück in Filterfarbe, je Typ ein Einbauteil vom Filter `tp_Standard`, das kein Medien-Filter einfärbt, ohne Formteile), Kurzname daneben, je Gewerk „Leitungen / Zubehör / Installationen / Geräte“. Braucht eine vorhandene Legende zum Duplizieren; eine vorhandene gleichnamige Legende wird neu aufgebaut. **Die Projektfilter werden nur gelesen, nie verändert.**
  - Maßstab: Knopf in der `tp_Legende …` starten und Maßstab wählen (oder nach Änderung von Hand den Knopf drücken). Bilder und Linien bleiben Modellgröße, Texte bekommen den Texttyp „<Basistyp> (tp_Legende 1-<Maßstab>)“ mit Schrift × Aufbau-Maßstab/Maßstab (Nutzerentscheidung „Alles kleiner, Text auch“). Aufbau-Maßstab per Extensible Storage an der Legende. Getestet 1:100, 1:200, zurück 1:50 (zurückgenommen); Nutzer: „klappt so halbwegs, vorerst so lassen“.
  - Verworfen: automatischer Hintergrund-Updater (`startup.py`, Revit stürzte beim Reload ab, Nutzer will keinen Hintergrunddienst), Inhalt als Beschriftungsfamilie (Rasterbilder dort fehlerhaft), Texte fest und Bilder umrechnen (Legende blieb auf dem Plan gleich groß).
- **PDF-Export 1.0**: gewählte Pläne (nur die im Projektbrowser sichtbaren) als PDF, eine je Plan oder alle in einer Datei; Papierformat aus dem Plankopf, Farbe, 300 dpi; vorhandene Dateien werden nicht überschrieben. Seit 10.12.2026 mit eigener Planliste im Firmen-Look (Suche, Alle/Keine), noch nicht vom Nutzer getestet.

### Hinweise für die Entwicklung

- Nach vielen Tests per Revit-Connector hängt der pyRevit-Reload minutenlang (10.12.2026 zweimal 2,5–4 min). Dann Revit neu starten statt neu laden. Während ein Fenster oder Bearbeitungsmodus in Revit offen ist, nimmt der Connector keine Aufträge an.

## Offene Punkte

- Freigabe und Vorgaben der IT für GitHub einholen (gibt es schon eine eigene Git-Plattform?).
- `LegendeErstellen` feinschleifen (später, laut Nutzer).
- Schreibrecht (Write) des Kollegen am Repo prüfen, Branch-Schutz und `CODEOWNERS` einrichten, Ablauf mit Pull Request testen.
- Verteilung an Nutzer:innen testen (Lese-Token oder Netzlaufwerk).
