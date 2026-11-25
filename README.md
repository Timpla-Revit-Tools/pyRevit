# Timpla Revit-Tools

Eigene Revit-Tools von Timpla für pyRevit.

| Person | GitHub | Rolle |
|---|---|---|
| Daniel Langner | [Dunial](https://github.com/Dunial) | Entwickler, Owner |
| Shadi Zaghloul | – | Entwickler |
| Maik Reichert | – | IT-Leitung, Owner (Budget) |

## Aktuelle Tools

Reiter **timpla**, Gruppe **TGA**:

- **Familie ersetzen**: tauscht platzierte Familientypen gegen andere aus.
- **Legende erstellen**: erstellt aus der aktiven Ansicht eine Legende mit Bildern der Leitungen und Bauteile.
- **PDF-Export**: exportiert ausgewählte Pläne als PDF.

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
- Jede Änderung vor dem Pull Request in Revit testen.
