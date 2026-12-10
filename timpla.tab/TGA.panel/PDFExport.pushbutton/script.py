# -*- coding: utf-8 -*-
"""Exportiert ausgewählte Pläne (Planansichten) als PDF."""
__title__ = u"PDF-\nExport"
__author__ = u"timpla"

import os
import re

from pyrevit import revit, DB, forms, script
from System.Collections.Generic import List
import sys
# lib-Ordner der Erweiterung sicher im Suchpfad (pyRevit findet ihn sonst erst nach einem Neustart)
_LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))), "lib")
if _LIB not in sys.path:
    sys.path.append(_LIB)
from tp_ui import Tool

VERSION = u"1.0"
ui = Tool(u"PDF-Export", VERSION)
try:            # IronPython 2
    unicode
except NameError:  # IronPython 3 / CPython
    unicode = str

doc = revit.doc
output = script.get_output()
cfg = script.get_config()


# ---------------------------------------------------------------- Hilfsfunktionen
def clean_filename(text):
    """Entfernt Zeichen, die in Windows-Dateinamen nicht erlaubt sind."""
    text = re.sub(r'[\\/:*?"<>|\r\n\t]+', u"-", text).strip().rstrip(u".")
    return text or u"Plan"


def sheet_label(sheet):
    return u"{} - {}".format(sheet.SheetNumber, sheet.Name)


def unique_path(folder, base):
    """Hängt (2), (3) … an, falls die Datei schon existiert."""
    path = os.path.join(folder, base + u".pdf")
    n = 2
    while os.path.exists(path):
        path = os.path.join(folder, u"{} ({}).pdf".format(base, n))
        n += 1
    return os.path.splitext(os.path.basename(path))[0]


def make_options(filename):
    opts = DB.PDFExportOptions()
    opts.FileName = filename
    opts.Combine = True                                  # eine Datei je Aufruf
    opts.PaperFormat = DB.ExportPaperFormat.Default      # Papierformat aus dem Plankopf
    opts.ZoomType = DB.ZoomType.Zoom
    opts.ZoomPercentage = 100
    opts.ColorDepth = DB.ColorDepthType.Color
    opts.RasterQuality = DB.RasterQualityType.High
    opts.ExportQuality = DB.PDFExportQualityType.DPI300
    opts.HideCropBoundaries = True
    opts.HideReferencePlane = True
    opts.HideScopeBoxes = True
    opts.HideUnreferencedViewTags = True
    opts.ReplaceHalftoneWithThinLines = False
    opts.MaskCoincidentLines = True
    return opts


# ---------------------------------------------------------------- 1. Pläne wählen
all_sheets = [s for s in DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet)
              if not s.IsPlaceholder and not s.IsTemplate and s.CanBePrinted]
if not all_sheets:
    ui.alert(u"Im Projekt gibt es keine druckbaren Pläne.", exitscript=True)

# Nur Pläne, die im Projektbrowser angezeigt werden: Filter der aktuellen
# Browser-Organisation für Pläne (Ansichtseinstellungen ARC/TGA).
org_name = u"-"
try:
    org = DB.BrowserOrganization.GetCurrentBrowserOrganizationForSheets(doc)
    org_name = DB.Element.Name.GetValue(org)
    sheets = [s for s in all_sheets if org.AreFiltersSatisfied(s.Id)]
except Exception as ex:
    org = None
    sheets = list(all_sheets)
    output.print_md(u"*Browser-Organisation nicht lesbar ({}), es werden alle Pläne angezeigt.*".format(ex))
if not sheets:
    ui.alert(u"Die Browser-Organisation „{}“ blendet alle Pläne aus.".format(org_name), exitscript=True)
sheets.sort(key=lambda s: (s.SheetNumber, s.Name))
hidden = len(all_sheets) - len(sheets)

options = {}
for s in sheets:
    options[sheet_label(s)] = s
labels = [sheet_label(s) for s in sheets]

picked = ui.select_from_list(labels,
                                   title=u"1/3 – Pläne wählen ({} von {}{})".format(
                                       len(sheets), len(all_sheets),
                                       u", {} im Browser ausgeblendet".format(hidden) if hidden else u""),
                                   button_name=u"Weiter", multiselect=True, width=800, height=600)
if not picked:
    script.exit()
picked_sheets = [options[l] for l in picked]

# ---------------------------------------------------------------- 2. Einzeln oder zusammen
mode = u"einzeln"
if len(picked_sheets) > 1:
    mode_key = ui.command_switch(
        [u"Eine PDF je Plan", u"Alle Pläne in einer PDF"],
        message=u"2/3 – Wie sollen die {} Pläne gespeichert werden?".format(len(picked_sheets)))
    if not mode_key:
        script.exit()
    mode = u"einzeln" if mode_key == u"Eine PDF je Plan" else u"gesamt"

combined_name = None
if mode == u"gesamt":
    default = clean_filename(doc.Title)
    combined_name = ui.ask_for_string(default=default, prompt=u"Dateiname der PDF (ohne .pdf):",
                                         title=u"PDF-Export")
    if not combined_name:
        script.exit()
    combined_name = clean_filename(combined_name)

# ---------------------------------------------------------------- 3. Zielordner
last = cfg.get_option("last_folder", u"")
folder = None
if last and os.path.isdir(last):
    choice = ui.command_switch(
        [u"Letzten Ordner verwenden", u"Anderen Ordner wählen"],
        message=u"3/3 – Zielordner (zuletzt: {})".format(last))
    if not choice:
        script.exit()
    if choice == u"Letzten Ordner verwenden":
        folder = last
if not folder:
    folder = forms.pick_folder(title=u"3/3 – Zielordner für die PDFs")
if not folder:
    script.exit()
cfg.last_folder = folder
script.save_config()

# ---------------------------------------------------------------- 4. Export
done, failed = [], []
jobs = []
if mode == u"gesamt":
    jobs.append((unique_path(folder, combined_name), picked_sheets))
else:
    for s in picked_sheets:
        jobs.append((unique_path(folder, clean_filename(sheet_label(s))), [s]))

with forms.ProgressBar(title=u"PDF-Export … ({value} von {max_value})", cancellable=True) as pb:
    for i, (fname, group) in enumerate(jobs):
        if pb.cancelled:
            break
        ids = List[DB.ElementId]([s.Id for s in group])
        try:
            ok = doc.Export(folder, ids, make_options(fname))
            if ok and os.path.exists(os.path.join(folder, fname + u".pdf")):
                done.append((fname, group))
            else:
                failed.append((fname, u"Revit hat keine Datei erzeugt"))
        except Exception as ex:
            failed.append((fname, unicode(ex)))
        pb.update_progress(i + 1, len(jobs))

# ---------------------------------------------------------------- 5. Bericht
output.print_md(u"## PDF-Export")
output.print_md(u"Ordner: `{}`".format(folder))
output.print_md(u"Erzeugt: **{}** Datei(en) | Fehlgeschlagen: **{}**".format(len(done), len(failed)))
for fname, group in done:
    output.print_md(u"- **{}.pdf** ({} Plan/Pläne)".format(fname, len(group)))
if failed:
    output.print_md(u"### Nicht exportiert")
    for fname, msg in failed:
        output.print_md(u"- {}: {}".format(fname, msg))
if len(done) < len(jobs) and not failed:
    output.print_md(u"*Export wurde abgebrochen.*")
if done:
    try:
        os.startfile(folder)
    except Exception:
        pass
