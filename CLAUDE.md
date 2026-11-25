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
- Das Repo ist lokal unter `C:\RevitTools\TimplaTools.extension` geklont (außerhalb von OneDrive). Auf GitHub gibt es bisher nur den ersten Commit.
- `CLAUDE.md` ist im Repo, `CLAUDE.local.md` steht in der `.gitignore` und bleibt lokal.
- 25.11.2026: In pyRevit ist `C:\RevitTools` als „Custom Extension Directory“ eingetragen; beide Knöpfe laufen aus dem Repo-Ordner (getestet). Knöpfe, `CLAUDE.md` und `.gitignore` sind lokal committet, aber noch nicht auf GitHub hochgeladen (Push).
- Seit 25.11.2026 liegen die Knöpfe im Repo: `timpla.tab` mit `Export.panel\PDFExport` und `Familien.panel\FamilieErsetzen` (verschoben aus dem früheren Ordner `timpla.extension`; dort gibt es keine Kopie mehr). **Das Repo ist ab jetzt die einzige gültige Version der Knöpfe.** Die MCP-Brücke (`revit-mcp-python.extension`) ist ein Fremdprojekt und gehört nicht ins Repo.
- Die Test-Organisation wird direkt zur echten Firmen-Organisation (umbenannt und Repo privat: erledigt; noch offen: Firmen-Nutzungsbedingungen durch die IT akzeptieren lassen, IT-Chef als Owner einladen).

## Offene Punkte

- Freigabe und Vorgaben der IT für GitHub einholen (gibt es schon eine eigene Git-Plattform?).
- Ersten Commit mit den Knöpfen in GitHub Desktop pushen („Push origin“).
- Einen dritten Testknopf anlegen, testen, committen und pushen.
- Kollegen einladen, Branch-Schutz und `CODEOWNERS` einrichten, Ablauf mit Pull Request testen.
- Verteilung an Nutzer:innen testen (Lese-Token oder Netzlaufwerk).
