# -*- coding: utf-8 -*-
"""Erstellt aus der aktiven Ansicht eine Legende mit 3D-Isometrie-Bildern:
- je Medium ein gerades Leitungsstück (Rohre, Kanäle, Kabeltrassen, Leerrohre) in der Filterfarbe
- je Typ ein Bauteil, das der graue Filter tp_Standard erfasst und kein Medien-Filter einfärbt
  (Formteile ausgenommen)
Unterteilt je Gewerk in Leitungen, Zubehör, Sanitärinstallationen und Geräte.
Die Filter des Projekts werden nur gelesen, nie verändert.

Maßstab: Den Knopf in der Legende (tp_Legende …) starten und den neuen Maßstab wählen. Die ganze
Legende wird einheitlich kleiner bzw. größer: Die Texte bekommen einen Texttyp mit passender
Schriftgröße (lib\tp_legende_massstab.py). Wurde der Maßstab schon von Hand geändert, zieht der
Knopf nur die Schrift nach."""
__title__ = u"Legende\nerstellen"
__author__ = u"timpla"

import os
import glob
import shutil
import tempfile
import time

import System
from System.Collections.Generic import List

from pyrevit import revit, DB, forms, script
import sys
# lib-Ordner der Erweiterung sicher im Suchpfad (pyRevit findet ihn sonst erst nach einem Neustart)
_LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))), "lib")
if _LIB not in sys.path:
    sys.path.append(_LIB)
from tp_legende_massstab import (LEGEND_PREFIX, store_scale, built_scale, adapt, needs_adapt,
                                 is_tp_legend)
from tp_ui import Tool

VERSION = u"1.1"
ui = Tool(u"Legende erstellen", VERSION)

try:            # IronPython 2
    unicode
except NameError:  # IronPython 3 / CPython
    unicode = str

doc = revit.doc
view = doc.ActiveView
output = script.get_output()

# ---------------------------------------------------------------- Einstellungen
STANDARD_FILTER = u"tp_Standard"                 # grauer Filter: daraus kommen die Bauteile
SKIP_FILTERS = (u"tp_Standard", u"tp_Dämmung")   # färben nicht nach Medium
LINE_CATS = [DB.BuiltInCategory.OST_PipeCurves, DB.BuiltInCategory.OST_DuctCurves,
             DB.BuiltInCategory.OST_CableTray, DB.BuiltInCategory.OST_Conduit]
FITTING_CATS = [DB.BuiltInCategory.OST_PipeFitting, DB.BuiltInCategory.OST_DuctFitting,
                DB.BuiltInCategory.OST_CableTrayFitting, DB.BuiltInCategory.OST_ConduitFitting]
ACCESSORY_CATS = [DB.BuiltInCategory.OST_PipeAccessory, DB.BuiltInCategory.OST_DuctAccessory]
FIXTURE_CATS = [DB.BuiltInCategory.OST_PlumbingFixtures]

# Abschnitte je Gewerk (Nummer = Reihenfolge), einheitlich neutral benannt
SEC_LINE, SEC_ACCESSORY, SEC_FIXTURE, SEC_DEVICE = 0, 1, 2, 3
SEC_TITLES = {SEC_LINE: u"Leitungen", SEC_ACCESSORY: u"Zubehör",
              SEC_FIXTURE: u"Installationen", SEC_DEVICE: u"Geräte"}

GEWERK_GUID = System.Guid("bb166471-0a57-4a01-9e82-f884d2bf2523")   # tp-TGA_Gewerk
GEWERK_ORDER = [u"SAN", u"HZG", u"RLT", u"ELT"]
GEWERK_TITLES = {u"SAN": u"Sanitär", u"HZG": u"Heizung", u"RLT": u"Lüftung", u"ELT": u"Elektro"}
NO_GEWERK = u"–"

FT = 304.8                 # mm je Fuß
IMG_PX = 300               # Bildgröße in Pixel
CELL_MM = 16.0             # Bildfeld auf dem Plan (quadratisch), Bild wird eingepasst
ROW_MM = 20.0              # Zeilenabstand auf dem Plan
HEAD_MM = 9.0              # Platz für eine Gewerk-Überschrift
GROUP_GAP_MM = 5.0         # Abstand vor einer neuen Überschrift
TEXT_GAP_MM = 4.0          # Abstand Bildfeld -> Text
COL_MM = 140.0             # Spaltenbreite
COL_MAX_MM = 400.0         # maximale Spaltenhöhe, danach neue Spalte
PIPE_PIECE_MM = 400.0      # Schnittbereich um ein Leitungsstück (Kantenlänge)
MARGIN_MM = 20.0           # Rand um Einbauteile im Schnittbereich



# ---------------------------------------------------------------- Hilfsfunktionen
def id_int(eid):
    try:
        return eid.Value
    except AttributeError:
        return eid.IntegerValue


def el_name(e):
    try:
        return DB.Element.Name.__get__(e)
    except Exception:
        return DB.Element.Name.GetValue(e)


def type_name(sym):
    p = sym.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
    if p is not None and p.AsString():
        return p.AsString()
    return el_name(sym)


def gewerk(typ):
    p = typ.get_Parameter(GEWERK_GUID)
    if p is not None and p.AsString():
        return p.AsString().strip().upper()
    parts = type_name(typ).split(u"_")
    if len(parts) > 2 and parts[0] == u"tp" and parts[1] == u"TGA":
        return parts[2].upper()
    return NO_GEWERK


def group_title(g):
    if g == NO_GEWERK:
        return u"Sonstige"
    return GEWERK_TITLES.get(g, g)


def group_rank(g):
    if g in GEWERK_ORDER:
        return GEWERK_ORDER.index(g)
    return len(GEWERK_ORDER) + (1 if g == NO_GEWERK else 0)


def short_name(name):
    """Typname ab Position 4, ohne den Zusatz _Medienlos."""
    parts = name.split(u"_")
    if len(parts) > 3 and parts[0] == u"tp" and parts[1] == u"TGA":
        parts = parts[3:]
        if len(parts) > 1 and parts[-1].lower() == u"medienlos":
            parts = parts[:-1]
        return u"_".join(parts)
    return name


def filter_source(v):
    """Ansicht oder Ansichtsvorlage, aus der die Filter stammen."""
    if v.ViewTemplateId != DB.ElementId.InvalidElementId:
        tpl = doc.GetElement(v.ViewTemplateId)
        if tpl is not None and tpl.GetFilters().Count:
            return tpl
    return v


def passing(pfe, v):
    """Elemente der Ansicht, die den Filter erfüllen (Filter ohne Regel: alle seiner Kategorien)."""
    col = DB.FilteredElementCollector(doc, v.Id) \
        .WherePasses(DB.ElementMulticategoryFilter(pfe.GetCategories())) \
        .WhereElementIsNotElementType()
    ef = pfe.GetElementFilter()
    if ef is not None:
        col = col.WherePasses(ef)
    return list(col)


def curve_length(e):
    loc = e.Location
    if isinstance(loc, DB.LocationCurve):
        return loc.Curve.Length
    return 0.0


def own_categories(e):
    """Kategorie des Bauteils plus die Kategorien aller verschachtelten Familien darin."""
    # Importe in Familien (eingebettete DWG/SAT-Geometrie von Herstellern) immer sichtbar lassen
    cats = set([id_int(e.Category.Id), int(DB.BuiltInCategory.OST_ImportObjectStyles)])
    stack = [e]
    while stack:
        cur = stack.pop()
        if not isinstance(cur, DB.FamilyInstance):
            continue
        for sid in cur.GetSubComponentIds():
            sub = doc.GetElement(sid)
            if sub is not None and sub.Category is not None:
                cats.add(id_int(sub.Category.Id))
                stack.append(sub)
    return cats


def solid_extents(e):
    """Min/Max der echten Körper (Solids) eines Bauteils. Der Begrenzungsrahmen von
    Herstellerfamilien ist oft viel größer (Anschlüsse, Hilfslinien), das Bauteil wäre dann winzig."""
    opt = DB.Options()
    opt.DetailLevel = DB.ViewDetailLevel.Fine
    pts = []

    def walk(geo):
        for g in geo:
            if isinstance(g, DB.GeometryInstance):
                walk(g.GetInstanceGeometry())
            elif isinstance(g, DB.Solid):
                try:
                    if g.Volume <= 1e-9:
                        continue
                    bb = g.GetBoundingBox()
                except Exception:
                    continue
                tr = bb.Transform
                for x in (bb.Min.X, bb.Max.X):
                    for y in (bb.Min.Y, bb.Max.Y):
                        for z in (bb.Min.Z, bb.Max.Z):
                            pts.append(tr.OfPoint(DB.XYZ(x, y, z)))
    try:
        walk(e.get_Geometry(opt) or [])
    except Exception:
        pass
    if not pts:
        bb = e.get_BoundingBox(None)
        return bb.Min, bb.Max
    return (DB.XYZ(min(p.X for p in pts), min(p.Y for p in pts), min(p.Z for p in pts)),
            DB.XYZ(max(p.X for p in pts), max(p.Y for p in pts), max(p.Z for p in pts)))


def section_box(e, is_line):
    """Schnittbereich: um die Mitte eines Leitungsstücks bzw. um das Bauteil."""
    if is_line:
        m = e.Location.Curve.Evaluate(0.5, True)
        h = PIPE_PIECE_MM / FT / 2.0
        lo, hi = DB.XYZ(m.X - h, m.Y - h, m.Z - h), DB.XYZ(m.X + h, m.Y + h, m.Z + h)
    else:
        mn, mx = solid_extents(e)
        d = MARGIN_MM / FT
        lo = DB.XYZ(mn.X - d, mn.Y - d, mn.Z - d)
        hi = DB.XYZ(mx.X + d, mx.Y + d, mx.Z + d)
    box = DB.BoundingBoxXYZ()
    box.Min, box.Max = lo, hi
    return box


# ---------------------------------------------------------------- Maßstab (Hilfen in lib\tp_legende_massstab.py)
SCALES = [10, 20, 25, 50, 75, 100, 150, 200, 250]


def adapt_legend_scale(v):
    """In einer tp_Legende gestartet: Maßstab wählen (oder einen von Hand geänderten Maßstab
    übernehmen) und die Schrift passend anlegen, damit die Legende einheitlich skaliert."""
    if built_scale(v) is None:
        ui.alert(u"In dieser Legende sind keine Bilder des Knopfs. Bitte die Grundriss- oder "
                    u"3D-Ansicht aktiv machen, aus der die Legende entstehen soll.", exitscript=True)
    if needs_adapt(v):
        # Maßstab wurde von Hand geändert: nur die Schrift nachziehen
        target = v.Scale
        if not ui.alert(u"Der Maßstab wurde auf 1:{} geändert, die Schrift passt noch nicht dazu.\n\n"
                           u"Schrift jetzt anpassen?".format(target), title=u"Legende: Maßstab",
                           yes=True, no=True):
            script.exit()
    else:
        choice = ui.ask_for_one_item([u"1:{}".format(s) for s in SCALES if s != v.Scale],
                                        prompt=u"Aktuell 1:{}. Neuer Maßstab der Legende:".format(v.Scale),
                                        title=u"Legende: Maßstab ändern")
        if not choice:
            script.exit()
        target = int(choice.split(u":")[1])
    t = DB.Transaction(doc, u"Legende: Maßstab 1:{}".format(target))
    t.Start()
    try:
        if v.Scale != target:
            v.Scale = target
        res = adapt(v)
        t.Commit()
    except Exception as ex:
        t.RollBack()
        ui.alert(u"Abgebrochen, es wurde nichts geändert:\n{}".format(ex), title=u"Legende: Maßstab",
                    exitscript=True)
    ui.alert(u"Legende jetzt 1:{}, Schrift angepasst ({} Texte).".format(target, res[2]),
                title=u"Legende: Maßstab")


if is_tp_legend(view):
    adapt_legend_scale(view)
    script.exit()

# ---------------------------------------------------------------- 1. Prüfen und sammeln
if view.IsTemplate or view.ViewType not in (
        DB.ViewType.FloorPlan, DB.ViewType.CeilingPlan, DB.ViewType.EngineeringPlan,
        DB.ViewType.Section, DB.ViewType.Elevation, DB.ViewType.ThreeD, DB.ViewType.AreaPlan):
    ui.alert(u"Bitte eine Grundriss-, Schnitt- oder 3D-Ansicht mit Bauteilen aktiv machen.\n\n"
                u"Zum Ändern des Maßstabs den Knopf in der Legende (tp_Legende …) starten.", exitscript=True)

base_legend = next((v for v in DB.FilteredElementCollector(doc).OfClass(DB.View)
                    if v.ViewType == DB.ViewType.Legend and not v.IsTemplate), None)
if base_legend is None:
    ui.alert(u"Im Projekt gibt es noch keine Legende. Revit kann Legenden nur durch Duplizieren "
                u"anlegen. Bitte einmal von Hand eine leere Legende erstellen (Ansicht → Legenden) "
                u"und den Knopf erneut starten.", exitscript=True)

src = filter_source(view)
filters = []                                   # nur lesen, nie verändern
for fid in src.GetFilters():
    f = doc.GetElement(fid)
    if isinstance(f, DB.ParameterFilterElement) and src.GetFilterVisibility(fid):
        filters.append(f)
media_filters = [f for f in filters if f.Name not in SKIP_FILTERS and f.GetElementFilter() is not None]
std = next((f for f in filters if f.Name == STANDARD_FILTER), None)
if std is None:
    ui.alert(u"In der Ansicht „{}“ ist der Filter {} nicht aktiv.".format(view.Name, STANDARD_FILTER),
                exitscript=True)

line_cat_ids = set(int(c) for c in LINE_CATS)
fitting_cat_ids = set(int(c) for c in FITTING_CATS)
accessory_cat_ids = set(int(c) for c in ACCESSORY_CATS)
fixture_cat_ids = set(int(c) for c in FIXTURE_CATS)

# Welcher Medien-Filter färbt welches Element? Bei Überschneidung („enthält“-Regel) gewinnt
# der längste Filtername, z. B. Regenwasser_Druckleitung vor Regenwasser.
colored = {}
for f in media_filters:
    for e in passing(f, view):
        cur = colored.get(id_int(e.Id))
        if cur is None or len(f.Name) > len(cur[0]):
            colored[id_int(e.Id)] = (f.Name, e)


def make_row(e, typ, section, text, is_line):
    g = gewerk(typ)
    return dict(gewerk=g, section=section, element=e, line=is_line, text=text,
                head=u"{} {}".format(group_title(g), SEC_TITLES[section]),
                sort=(group_rank(g), g, section, text.lower()))


rows = []
# Leitungen je Medium (gerade Stücke in Filterfarbe)
media = {}
for fname, e in colored.values():
    if e.Category is not None and id_int(e.Category.Id) in line_cat_ids:
        media.setdefault(fname, []).append(e)
for fname, els in media.items():
    rep = max(els, key=curve_length)           # längstes Stück als Vertreter
    medium = (fname[3:] if fname.startswith(u"tp_") else fname).replace(u"_", u"-")
    rows.append(make_row(rep, doc.GetElement(rep.GetTypeId()), SEC_LINE, medium, True))

# Graue Bauteile: Familien der Ansicht, die der Filter tp_Standard erfasst und die kein
# Medien-Filter einfärbt (ohne Formteile, ohne verschachtelte Familien), je Typ ein Exemplar
seen = set()
for e in passing(std, view):
    if not isinstance(e, DB.FamilyInstance) or e.SuperComponent is not None or e.Category is None:
        continue
    cid = id_int(e.Category.Id)
    if cid in fitting_cat_ids or id_int(e.Id) in colored:
        continue
    sid = id_int(e.Symbol.Id)
    if sid in seen or e.get_BoundingBox(None) is None:
        continue
    seen.add(sid)
    if cid in accessory_cat_ids:
        section = SEC_ACCESSORY
    elif cid in fixture_cat_ids:
        section = SEC_FIXTURE
    else:
        section = SEC_DEVICE
    rows.append(make_row(e, e.Symbol, section, short_name(type_name(e.Symbol)), False))

if not rows:
    ui.alert(u"In der Ansicht „{}“ wurden weder Leitungen mit Medium noch graue Bauteile "
                u"gefunden.".format(view.Name), exitscript=True)

rows.sort(key=lambda r: r[u"sort"])

legend_name = LEGEND_PREFIX + view.Name
old_legend = next((v for v in DB.FilteredElementCollector(doc).OfClass(DB.View)
                   if v.ViewType == DB.ViewType.Legend and not v.IsTemplate and v.Name == legend_name), None)

n_line = len([r for r in rows if r[u"line"]])
msg = (u"Legende „{}“ erstellen?\n\n"
       u"   {} Leitungen (je Medium ein gerades Stück)\n"
       u"   {} graue Bauteile (Zubehör, Sanitärinstallationen, Geräte)"
       ).format(legend_name, n_line, len(rows) - n_line)
if old_legend is not None:
    msg += (u"\n\nDie Legende gibt es schon. Ihr Inhalt wird neu aufgebaut; "
            u"wo sie auf Plänen platziert ist, bleibt sie platziert.")
if not ui.alert(msg, title=u"Legende erstellen", yes=True, no=True):
    script.exit()

# ---------------------------------------------------------------- 2. Hilfs-3D-Ansichten
vft3d = next(t for t in DB.FilteredElementCollector(doc).OfClass(DB.ViewFamilyType)
             if t.ViewFamily == DB.ViewFamily.ThreeDimensional)
model_cats = [c for c in doc.Settings.Categories if c.CategoryType == DB.CategoryType.Model]
extra_hide = [DB.BuiltInCategory.OST_SectionBox, DB.BuiltInCategory.OST_Levels,
              DB.BuiltInCategory.OST_Grids, DB.BuiltInCategory.OST_Cameras]
white = DB.Color(255, 255, 255)

stamp = time.strftime("%H%M%S")
tmp_dir = os.path.join(tempfile.gettempdir(), u"tp_legende_" + stamp)
os.makedirs(tmp_dir)

tg = DB.TransactionGroup(doc, u"Legende erstellen: {}".format(legend_name))
tg.Start()
failed = []
temp_views = []
legend = None
try:
    t = DB.Transaction(doc, u"Legende: 3D-Ansichten")
    t.Start()
    for i, r in enumerate(rows):
        e = r[u"element"]
        try:
            v3 = DB.View3D.CreateIsometric(doc, vft3d.Id)
            v3.ViewTemplateId = DB.ElementId.InvalidElementId   # Standardvorlage würde Filter sperren
            v3.Name = u"tpLEG_{}_{:04d}".format(stamp, i)
            v3.DetailLevel = DB.ViewDetailLevel.Fine
            v3.DisplayStyle = DB.DisplayStyle.FlatColors        # zeigt die Filterfarben
            try:
                v3.Discipline = DB.ViewDiscipline.Coordination
            except Exception:
                pass
            try:
                v3.SetBackground(DB.ViewDisplayBackground.CreateGradient(white, white, white))
            except Exception:
                pass
            for f in filters:                                   # Filterfarben übernehmen
                v3.AddFilter(f.Id)
                v3.SetFilterVisibility(f.Id, True)
                v3.SetFilterOverrides(f.Id, src.GetFilterOverrides(f.Id))
            own = e.Category.Id
            keep = own_categories(e)
            for c in model_cats:                                # nur die eigenen Kategorien zeigen
                if id_int(c.Id) not in keep and v3.CanCategoryBeHidden(c.Id):
                    try:
                        v3.SetCategoryHidden(c.Id, True)
                    except Exception:
                        pass
            for bic in extra_hide:
                try:
                    v3.SetCategoryHidden(DB.ElementId(bic), True)
                except Exception:
                    pass
            for c in model_cats:                                # in neuen 3D-Ansichten teils aus
                if id_int(c.Id) in keep:
                    try:
                        v3.SetCategoryHidden(c.Id, False)
                    except Exception:
                        pass
            box = section_box(e, r[u"line"])
            v3.SetSectionBox(box)
            v3.IsSectionBoxActive = True
            mine = set(id_int(i) for i in e.GetSubComponentIds()) if isinstance(e, DB.FamilyInstance) else set()
            nb = [x.Id for x in DB.FilteredElementCollector(doc)
                  .WherePasses(DB.ElementMulticategoryFilter(
                      List[DB.ElementId]([c.Id for c in model_cats if id_int(c.Id) in keep])))
                  .WherePasses(DB.BoundingBoxIntersectsFilter(DB.Outline(box.Min, box.Max)))
                  .WhereElementIsNotElementType()
                  if x.Id != e.Id and id_int(x.Id) not in mine
                  and not (isinstance(x, DB.FamilyInstance) and x.SuperComponent is not None
                           and id_int(x.SuperComponent.Id) == id_int(e.Id))
                  and x.CanBeHidden(v3)]                         # Nachbarn in den sichtbaren Kategorien
            if nb:
                v3.HideElements(List[DB.ElementId](nb))
            temp_views.append((r, v3))
        except Exception as ex:
            failed.append((r[u"text"], u"3D-Ansicht: {}".format(ex)))
    t.Commit()

    # ------------------------------------------------------------ 3. Bilder exportieren (ein Aufruf)
    if temp_views:
        opts = DB.ImageExportOptions()
        opts.ExportRange = DB.ExportRange.SetOfViews
        opts.SetViewsAndSheets(List[DB.ElementId]([v3.Id for _, v3 in temp_views]))
        opts.FilePath = os.path.join(tmp_dir, u"leg")
        opts.ZoomType = DB.ZoomFitType.FitToPage
        opts.FitDirection = DB.FitDirectionType.Horizontal
        opts.PixelSize = IMG_PX
        opts.ImageResolution = DB.ImageResolution.DPI_150
        opts.HLRandWFViewsFileType = DB.ImageFileType.PNG
        opts.ShadowViewsFileType = DB.ImageFileType.PNG
        doc.ExportImage(opts)
        for r, v3 in temp_views:
            files = glob.glob(os.path.join(tmp_dir, u"*{}.png".format(v3.Name)))
            if files:
                r[u"image"] = files[0]
            else:
                failed.append((r[u"text"], u"kein Bild erzeugt"))

    # ------------------------------------------------------------ 4. Legende aufbauen
    t = DB.Transaction(doc, u"Legende: aufbauen")
    t.Start()
    if old_legend is not None:
        # vorhandene Legende weiterverwenden (bleibt auf Plänen platziert), nur Inhalt leeren
        legend = old_legend
        content = List[DB.ElementId]([e.Id for e in DB.FilteredElementCollector(doc).OwnedByView(legend.Id)
                                      if e.Category is not None])   # nur Bilder, Texte, Linien …
        old_types = set(img.GetTypeId() for img in
                        DB.FilteredElementCollector(doc, legend.Id).OfClass(DB.ImageInstance))
        if content.Count:
            doc.Delete(content)
        for tid in old_types:
            try:
                doc.Delete(tid)
            except Exception:
                pass
    else:
        legend = doc.GetElement(base_legend.Duplicate(DB.ViewDuplicateOption.Duplicate))
        legend.Name = legend_name
    k = legend.Scale / FT                      # Plan-mm -> Modell-Fuß

    def P(x_mm, y_mm):
        return DB.XYZ(x_mm * k, y_mm * k, 0)

    text_type = doc.GetDefaultElementTypeId(DB.ElementTypeGroup.TextNoteType)
    mid_opts = DB.TextNoteOptions(text_type)
    mid_opts.HorizontalAlignment = DB.HorizontalTextAlignment.Left
    mid_opts.VerticalAlignment = DB.VerticalTextAlignment.Middle
    head_opts = DB.TextNoteOptions(text_type)
    head_opts.HorizontalAlignment = DB.HorizontalTextAlignment.Left
    head_opts.VerticalAlignment = DB.VerticalTextAlignment.Bottom

    def header(x, y, title):
        note = DB.TextNote.Create(doc, legend.Id, P(x, y - HEAD_MM + 3.0), title, head_opts)
        ft = note.GetFormattedText()
        ft.SetBoldStatus(True)
        note.SetFormattedText(ft)
        line = DB.Line.CreateBound(P(x, y - HEAD_MM + 2.0), P(x + COL_MM - 8.0, y - HEAD_MM + 2.0))
        doc.Create.NewDetailCurve(legend, line)

    placed = [r for r in rows if u"image" in r]
    x, y, last = 0.0, 0.0, None
    for r in placed:
        g = r[u"head"]
        need = ROW_MM + (HEAD_MM + GROUP_GAP_MM if g != last else 0.0)
        if y < 0 and -y + need > COL_MAX_MM:   # neue Spalte
            x += COL_MM
            if g == last:
                # Gewerk läuft weiter: keine zweite Überschrift, Zeilen bündig zur Nachbarspalte
                y = -HEAD_MM
            else:
                y = 0.0
        if g != last:
            if y < 0:
                y -= GROUP_GAP_MM
            header(x, y, g)
            y -= HEAD_MM
            last = g
        cy = y - ROW_MM / 2.0                  # Zeilenmitte
        cx = x + CELL_MM / 2.0
        try:
            it = DB.ImageType.Create(doc, DB.ImageTypeOptions(r[u"image"], False, DB.ImageTypeSource.Import))
            img = DB.ImageInstance.Create(doc, legend, it.Id,
                                          DB.ImagePlacementOptions(P(cx, cy), DB.BoxPlacement.Center))
            img.LockProportions = True
            if img.Height > img.Width:         # ins quadratische Feld einpassen
                img.Height = CELL_MM * k
            else:
                img.Width = CELL_MM * k
            img.SetLocation(P(cx, cy), DB.BoxPlacement.Center)
            DB.TextNote.Create(doc, legend.Id, P(x + CELL_MM + TEXT_GAP_MM, cy), r[u"text"], mid_opts)
        except Exception as ex:
            failed.append((r[u"text"], u"Legende: {}".format(ex)))
        y -= ROW_MM

    store_scale(legend, legend.Scale)          # für spätere Maßstabswechsel merken

    for r, v3 in temp_views:                   # Hilfsansichten wieder löschen
        try:
            doc.Delete(v3.Id)
        except Exception:
            pass
    t.Commit()
    tg.Assimilate()
except Exception as ex:
    tg.RollBack()
    shutil.rmtree(tmp_dir, ignore_errors=True)
    ui.alert(u"Abgebrochen, es wurde nichts geändert:\n{}".format(ex), title=u"Legende erstellen",
                exitscript=True)

shutil.rmtree(tmp_dir, ignore_errors=True)

# ---------------------------------------------------------------- 5. Bericht und öffnen
done = len([r for r in rows if u"image" in r])
output.print_md(u"## Legende erstellen")
output.print_md(u"Legende **{}** aus Ansicht *{}*: **{}** Zeilen ({} Leitungen, {} graue Bauteile)".format(
    legend_name, view.Name, done, n_line, len(rows) - n_line))
if failed:
    output.print_md(u"### Nicht in der Legende ({})".format(len(failed)))
    for text, err in failed:
        output.print_md(u"- {}: {}".format(text, err))
try:
    revit.uidoc.ActiveView = legend
except Exception:
    pass
