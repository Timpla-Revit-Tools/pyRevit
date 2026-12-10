# Timpla Revit-Tools

Eigene Revit-Tools von Timpla für pyRevit.

| Person | GitHub | Rolle |
|---|---|---|
| Daniel Langner | [Dunial](https://github.com/Dunial) | Entwickler, Owner |
| Shadi Zaghloul | – | Entwickler |
| Maik Reichert | – | IT-Leitung, Owner (Budget) |

## Aktuelle Tools

Reiter **timpla**, Gruppe **TGA**:

| Knopf | Was er macht | Version |
|---|---|---|
| **Familie ersetzen** | Typ durch anderen ersetzen. Je Bauteil einen Ursprung anklicken (z. B. Anschluss), beide liegen danach aufeinander. In der Vorschau lässt sich das neue Bauteil drehen; gilt auch für gekippte Bauteile (z. B. in der Wand). | 2.1 |
| **Legende erstellen** | Legende mit 3D-Bildern aus der aktiven Ansicht. In der Legende gestartet: Maßstab ändern, Schrift passt sich an. | 1.1 |
| **PDF-Export** | Gewählte Pläne als PDF, einzeln oder in einer Datei. | 1.0 |

Gemeinsame Hilfen liegen in `lib/` (Firmen-Look `tp_ui.py`, Logo, Legenden-Maßstab).

## So ändern wir etwas (Vier-Augen-Prinzip)

Nie direkt auf `main` arbeiten. `main` bekommen alle Kolleg:innen.

1. Neuen **Branch** anlegen – eine eigene Arbeitskopie neben `main`.
2. Ändern und in Revit **testen**.
3. **Commit** – Änderung lokal speichern, mit kurzer deutscher Nachricht.
4. Branch **pushen** – auf GitHub hochladen.
5. **Pull Request** stellen – Anfrage, den Branch in `main` zu übernehmen. Die andere entwickelnde Person prüft.
6. Nach **Freigabe**: **Merge** – der Branch wird in `main` übernommen.

## Regeln

- Keine Revit-Modelle oder Familien (`.rvt`, `.rfa`) ins Repo.
- Keine Zugangsdaten, Passwörter, Server-Pfade oder Projektdaten.
- Code muss mit IronPython 2.7 laufen.
- Fenster und Dialoge über `lib/tp_ui.py` (Firmenfarben, Logo, Signatur mit Versionsnummer); bei Änderungen die `VERSION` im Knopf erhöhen.
- Jede Änderung vor dem Pull Request in Revit testen.
