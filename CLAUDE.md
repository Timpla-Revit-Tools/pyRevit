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
- 25.11.2026: `FamilieErsetzen` überarbeitet (committet und gepusht als „Knöpfe in Gruppe TGA, Legende erstellen ergänzt“; vom Nutzer in Revit getestet, funktioniert): Bereich wählbar (aktive Ansicht oder gesamtes Projekt), beide Auswahllisten zeigen nur Typen, die im Projekt platziert sind, in einem eigenen Auswahlfenster (Suchfeld, grau hinterlegte Überschriften je Gewerk: SAN, HZG, RLT, ELT, unten „Sonstige“; Gewerk aus `tp-TGA_Gewerk`, sonst aus dem Typnamen). Überschriften per Klick auf- und zuklappbar (plus „Alle auf-/zuklappen“). Angezeigt wird standardmäßig der Typname ab Position 4 (Bauteil_Hersteller_Medium), per Häkchen „Vollständige Typnamen anzeigen“ der ganze Name (Einstellung wird gemerkt); der Familienname nur bei gleichen Typnamen. Keine Trennung nach ARC/TGA (bewusst weggelassen).
- 25.11.2026: Neuer Knopf `LegendeErstellen` (in `TGA.panel`; committet und gepusht; Probeläufe per Revit-Connector erfolgreich, Feinschliff „später“ laut Nutzer): erstellt aus der aktiven Ansicht die Legende „tp_Legende <Ansicht>“ mit 3D-Isometrie-Bildern (je Medium ein gerades Leitungsstück in Filterfarbe, je Typ ein Einbauteil vom Filter `tp_Standard`), Kurzname daneben, gruppiert nach Gewerk. Echte Legendenbauteile können keine Isometrie, daher Bilder (Momentaufnahme, bei Änderungen neu erzeugen). Braucht mindestens eine vorhandene Legende im Projekt zum Duplizieren. Überarbeitet nach erstem Test (Revit hing): Hilfs-3D-Ansichten blenden nur Kategorien und Nachbarn im Schnittbereich aus (statt jedes Element), Darstellung „Einfarbig“ für die Filterfarben, „Importe in Familien“ bleibt sichtbar, Ausschnitt aus den echten Körpern, ein einziger Bildexport, Raster mit Überschriften je Gewerk; eine vorhandene Legende wird inhaltlich neu aufgebaut. Probelauf in der Bibliothek (Ebene 0, zurückgenommen): 43 Zeilen in ca. 7 s. Beschriftung ohne den Zusatz „_Medienlos“. Läuft ein Gewerk in die nächste Spalte weiter, wird die Überschrift nicht wiederholt. Auswahl (Nutzerwunsch 25.11.2026): graue Bauteile = Familien, die der Filter `tp_Standard` erfasst und kein Medien-Filter einfärbt (ohne Formteile), unterteilt je Gewerk mit einheitlich neutralen Überschriften „<Gewerk> Leitungen / Zubehör / Installationen / Geräte“ (Zubehör = Rohr-/Luftkanalzubehör, Installationen = Sanitärinstallationen). **Die Projektfilter werden nur gelesen, nie verändert** (tp_Standard ist identisch mit Britz geprüft).
- Die Test-Organisation wird direkt zur echten Firmen-Organisation (umbenannt und Repo privat: erledigt; noch offen: Firmen-Nutzungsbedingungen durch die IT akzeptieren lassen, IT-Chef als Owner einladen).
- 25.11.2026: Entschieden: Der IT-Chef wird **Owner** (keine zusätzliche Billing-Manager-Rolle nötig) und übernimmt Budget, Buchung von GitHub Team und Abrechnung. Namen und Rollen stehen in der `README.md`.
- 25.11.2026: `README.md` als kurze Einweisung neu geschrieben, auf Nutzerwunsch bewusst schlank: nur Personen-Tabelle, Knöpfe, Ablauf (Vier-Augen-Prinzip) und Regeln. Weitere Abschnitte (Einrichtung, Installation, Aufbau) nur auf Wunsch ergänzen. Noch nicht committet. Bei neuen oder geänderten Knöpfen die Liste in der README mitpflegen.

## Offene Punkte

- Freigabe und Vorgaben der IT für GitHub einholen (gibt es schon eine eigene Git-Plattform?).
- `LegendeErstellen` feinschleifen (später, laut Nutzer).
- Kollegen einladen, Branch-Schutz und `CODEOWNERS` einrichten, Ablauf mit Pull Request testen.
- Verteilung an Nutzer:innen testen (Lese-Token oder Netzlaufwerk).
