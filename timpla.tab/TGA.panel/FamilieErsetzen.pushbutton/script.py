# -*- coding: utf-8 -*-
"""Ersetzt alle Exemplare eines Familientyps durch einen anderen (aktive Ansicht oder Projekt).
Je Bauteil ein Ursprung wählbar; beim Ersetzen liegen die Ursprünge aufeinander, das neue
Bauteil lässt sich in der Vorschau noch drehen."""
__title__ = u"Familie\nersetzen"
__author__ = u"timpla"

import math
from collections import defaultdict

import System
import clr
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")
clr.AddReference("WindowsBase")
from System.Windows import (Window, Thickness, WindowStartupLocation, FontWeights,
                            HorizontalAlignment, VerticalAlignment, GridLength, GridUnitType, Point,
                            TextWrapping, TextTrimming, CornerRadius)
from System.Windows.Controls import (DockPanel, Dock, TextBox, TextBlock, ListBox, ListBoxItem,
                                     Button, Border, StackPanel, Orientation, CheckBox, Grid,
                                     ColumnDefinition, RowDefinition, Canvas)
from System.Windows.Input import Cursors, MouseButton
from System.Windows.Media import (SolidColorBrush, Color, Brushes, StreamGeometry, FillRule,
                                  DrawingGroup, GeometryDrawing, DrawingImage, MatrixTransform,
                                  RenderOptions, EdgeMode, Pen, PenLineJoin)
from System.Windows.Controls import Image, RadioButton
from System.Windows.Shapes import Path, Ellipse, Line

from pyrevit import revit, DB, forms, script
import os
import sys
# lib-Ordner der Erweiterung sicher im Suchpfad (pyRevit findet ihn sonst erst nach einem Neustart)
_LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))), "lib")
if _LIB not in sys.path:
    sys.path.append(_LIB)
from tp_ui import Tool, DARK, GREEN, LINE, MUTED, SOFT, card, small_button, button as ui_button
from tp_ui import text as ui_text

VERSION = u"2.1"
ui = Tool(u"Familie ersetzen", VERSION)

try:            # IronPython 2
    unicode
except NameError:  # IronPython 3 / CPython
    unicode = str

doc = revit.doc
uidoc = revit.uidoc
view = doc.ActiveView
output = script.get_output()
cfg = script.get_config()

MM = 304.8
TOL_POS_MM = 1.0      # erlaubte Lageabweichung
TOL_ROT_DEG = 0.5     # erlaubte Drehabweichung
MAX_SEGMENTS = 60000  # Obergrenze Linienstücke je Draufsicht (Drahtmodell)
MAX_TRIANGLES = 120000  # Obergrenze Dreiecke je Draufsicht (schattiert)
SNAP_PX = 12.0        # Fangradius in Bildschirmpunkten

GEWERK_GUID = System.Guid("bb166471-0a57-4a01-9e82-f884d2bf2523")   # tp-TGA_Gewerk (Typparameter)
GEWERK_ORDER = [u"SAN", u"HZG", u"RLT", u"ELT"]
GEWERK_TITLES = {u"SAN": u"SAN – Sanitär", u"HZG": u"HZG – Heizung",
                 u"RLT": u"RLT – Lüftung", u"ELT": u"ELT – Elektro"}
NO_GEWERK = u"–"


# ---------------------------------------------------------------- Hilfsfunktionen
def type_name(sym):
    """Typname – funktioniert unter IronPython 2 und 3 (dort ist Element.Name ein Descriptor)."""
    p = sym.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
    if p is not None and p.AsString():
        return p.AsString()
    try:
        return DB.Element.Name.__get__(sym)
    except Exception:
        return DB.Element.Name.GetValue(sym)


def id_int(eid):
    """ElementId als Zahl (IntegerValue ist ab Revit 2024 veraltet)."""
    try:
        return eid.Value
    except AttributeError:
        return eid.IntegerValue


def gewerk(sym):
    """Gewerk aus tp-TGA_Gewerk, sonst aus dem Typnamen (tp_TGA_<Gewerk>_...), sonst '–'."""
    p = sym.get_Parameter(GEWERK_GUID)
    if p is not None and p.AsString():
        return p.AsString().strip().upper()
    parts = type_name(sym).split(u"_")
    if len(parts) > 2 and parts[0] == u"tp" and parts[1] == u"TGA":
        return parts[2].upper()
    return NO_GEWERK


def category_name(sym):
    return sym.Category.Name if sym.Category is not None else u"Sonstige"


def group_title(sym):
    """Überschrift: TGA-Gewerk, wenn vorhanden, sonst die Revit-Kategorie (z. B. Türen,
    Möbel). So funktioniert die Liste auch für Architektur und andere Fachbereiche."""
    g = gewerk(sym)
    if g == NO_GEWERK:
        return category_name(sym)
    return GEWERK_TITLES.get(g, g)


def sort_key(sym):
    """Sortierung: SAN, HZG, RLT, ELT, weitere Gewerke, dann Kategorien alphabetisch;
    darin nach Typname."""
    g = gewerk(sym)
    if g in GEWERK_ORDER:
        rank, key = GEWERK_ORDER.index(g), g
    elif g != NO_GEWERK:
        rank, key = len(GEWERK_ORDER), g
    else:
        rank, key = len(GEWERK_ORDER) + 1, category_name(sym).lower()
    return (rank, key, type_name(sym).lower(), sym.Family.Name.lower())


def short_name(name):
    """Typname ab Position 4 (Bauteil_Hersteller_Medium), wenn er mit tp_TGA_ beginnt."""
    parts = name.split(u"_")
    if len(parts) > 3 and parts[0] == u"tp" and parts[1] == u"TGA":
        return u"_".join(parts[3:])
    return name


def build_entries(placed, count_suffix=u"×"):
    """Liste (Überschrift, voller Text, Kurztext, TypId), sortiert. Angezeigt wird nur der
    Typname; der Familienname kommt nur dazu, wenn derselbe Typname mehrfach vorkommt."""
    syms = [doc.GetElement(sid) for sid in placed]
    syms.sort(key=sort_key)
    names = defaultdict(int)
    for s in syms:
        names[type_name(s)] += 1
    entries = []
    for s in syms:
        full = type_name(s)
        short = short_name(full)
        extra = u"   ({}{})".format(len(placed[s.Id]), count_suffix)
        if names[full] > 1:
            extra = u"   [{}]".format(s.Family.Name) + extra
        entries.append((group_title(s), full + extra, short + extra, s.Id))
    return entries


# ---------------------------------------------------------------- Draufsicht: Geometrie und Fangpunkte
KIND_INSERT, KIND_CONN, KIND_CENTER, KIND_VERTEX = 0, 1, 2, 3
KIND_TEXT = {KIND_INSERT: u"Einfügepunkt", KIND_CONN: u"Anschluss",
             KIND_CENTER: u"Kreismittelpunkt", KIND_VERTEX: u"Eckpunkt"}


_plan_cache = []


def plan_view():
    """Aktive Ansicht, wenn sie ein Grundriss ist, sonst der erste Grundriss im Projekt."""
    if not _plan_cache:
        v = doc.ActiveView
        if not (isinstance(v, DB.ViewPlan) and not v.IsTemplate):
            v = next((x for x in DB.FilteredElementCollector(doc).OfClass(DB.ViewPlan)
                      if not x.IsTemplate and x.ViewType == DB.ViewType.FloorPlan), None)
        _plan_cache.append(v)
    return _plan_cache[0]


BASE_RGB = (190, 190, 190)                          # Farbe ohne Material
_mat_rgb = {}

# Ansichten: (Name, Achse nach rechts, Achse nach oben, Blickrichtung zum Betrachter),
# alles in Familienkoordinaten. So lässt sich ein Punkt eindeutig räumlich festlegen.
VIEWS = [
    (u"Draufsicht", (1, 0, 0), (0, 1, 0), (0, 0, 1)),
    (u"Vorne", (1, 0, 0), (0, 0, 1), (0, -1, 0)),
    (u"Links", (0, -1, 0), (0, 0, 1), (-1, 0, 0)),
    (u"Rechts", (0, 1, 0), (0, 0, 1), (1, 0, 0)),
]


def project(view, x, y, z):
    """Punkt (Familienkoordinaten) -> (rechts, oben, Tiefe zum Betrachter)."""
    _, u, v, w = VIEWS[view]
    return (x * u[0] + y * u[1] + z * u[2],
            x * v[0] + y * v[1] + z * v[2],
            x * w[0] + y * w[1] + z * w[2])


def material_rgb(mat_id):
    """Schattierungsfarbe des Materials (wie in Revit „Schattiert“), sonst Grau."""
    key = id_int(mat_id)
    if key not in _mat_rgb:
        rgb = BASE_RGB
        m = doc.GetElement(mat_id) if key > 0 else None
        if isinstance(m, DB.Material):
            try:
                c = m.Color
                if c is not None and c.IsValid:
                    rgb = (c.Red, c.Green, c.Blue)
            except Exception:
                pass
        _mat_rgb[key] = rgb
    return _mat_rgb[key]


SOFT_COS = math.cos(math.radians(25))


def soft_edge(e):
    """Kante zwischen zwei fast gleich geneigten Flächen (z. B. Facetten eines importierten,
    in Dreiecke zerlegten Körpers): wird wie in Revit nicht gezeichnet."""
    try:
        f0, f1 = e.GetFace(0), e.GetFace(1)
        if f0 is None or f1 is None:
            return False
        n0 = f0.ComputeNormal(e.EvaluateOnFace(0.5, f0))
        n1 = f1.ComputeNormal(e.EvaluateOnFace(0.5, f1))
        return n0.DotProduct(n1) > SOFT_COS
    except Exception:
        return False


def preview_data(sym, inst):
    """Geometrie eines Exemplars in Familienkoordinaten (Fuß), damit der Ursprung für jedes
    Exemplar gilt, egal wie es im Projekt gedreht oder gekippt ist:
    edges  – Kanten als 3D-Linien (x1, y1, z1, x2, y2, z2)
    meshes – Flächen als Dreiecksnetze (Punkte, Dreiecke, Normalen, Farbe)
    snaps  – Fangpunkte (x, y, z, Art, Text)"""
    tinv = inst.GetTransform().Inverse
    opt = DB.Options()
    opt.DetailLevel = DB.ViewDetailLevel.Fine
    edges = []
    meshes = []
    snaps = {}
    count = [0]

    def add_mesh(mesh, tr, rgb):
        n = mesh.NumTriangles
        if n == 0 or count[0] + n > MAX_TRIANGLES:
            return
        count[0] += n
        pts = [tr.OfPoint(p) for p in mesh.Vertices]
        verts = [(p.X, p.Y, p.Z) for p in pts]
        idx, nrm = [], []
        for i in range(n):
            t = mesh.get_Triangle(i)
            a, b, c = int(t.get_Index(0)), int(t.get_Index(1)), int(t.get_Index(2))
            pa, pb, pc = pts[a], pts[b], pts[c]
            nv = (pb - pa).CrossProduct(pc - pa)
            ln = nv.GetLength()
            if ln < 1e-12:
                continue
            idx.append((a, b, c))
            nrm.append((nv.X / ln, nv.Y / ln, nv.Z / ln))
        meshes.append((verts, idx, nrm, rgb))

    def add_snap(p, kind, text=None):
        key = (round(p.X * MM, 1), round(p.Y * MM, 1), round(p.Z * MM, 1))
        old = snaps.get(key)
        if old is None or kind < old[3]:
            snaps[key] = (p.X, p.Y, p.Z, kind, text or KIND_TEXT[kind])

    def add_curve(c, tr):
        try:
            pts = [tr.OfPoint(p) for p in c.Tessellate()]
        except Exception:
            return
        for i in range(len(pts) - 1):
            if len(edges) >= MAX_SEGMENTS:
                break
            a, b = pts[i], pts[i + 1]
            edges.append((a.X, a.Y, a.Z, b.X, b.Y, b.Z))
        if pts:
            add_snap(pts[0], KIND_VERTEX)
            add_snap(pts[-1], KIND_VERTEX)
        if isinstance(c, DB.Arc):
            add_snap(tr.OfPoint(c.Center), KIND_CENTER)

    def walk(geo, tr):
        for g in geo:
            if isinstance(g, DB.GeometryInstance):
                walk(g.GetSymbolGeometry(), tr.Multiply(g.Transform))
            elif isinstance(g, DB.Solid):
                if g.Faces.Size == 0:
                    continue
                for e in g.Edges:
                    try:
                        if soft_edge(e):
                            continue
                        add_curve(e.AsCurve(), tr)
                    except Exception:
                        pass
                for f in g.Faces:
                    try:
                        add_mesh(f.Triangulate(0.5), tr, material_rgb(f.MaterialElementId))
                    except Exception:
                        pass
            elif isinstance(g, DB.Curve):
                add_curve(g, tr)
            elif isinstance(g, DB.Mesh):
                add_mesh(g, tr, material_rgb(g.MaterialElementId))
            elif isinstance(g, DB.Point):
                add_snap(tr.OfPoint(g.Coord), KIND_VERTEX)

    def walk_element(e, o):
        """Geometrie des Exemplars samt verschachtelter, gemeinsam genutzter Unterfamilien
        (die sind eigene Elemente und stecken nicht in get_Geometry)."""
        stack, seen = [e], set()
        while stack:
            cur = stack.pop()
            if id_int(cur.Id) in seen:
                continue
            seen.add(id_int(cur.Id))
            try:
                walk(cur.get_Geometry(o) or [], tinv)
            except Exception:
                pass
            if isinstance(cur, DB.FamilyInstance):
                for sid in cur.GetSubComponentIds():
                    sub = doc.GetElement(sid)
                    if sub is not None:
                        stack.append(sub)

    walk_element(inst, opt)
    if not edges and not meshes:
        # nur 2D-Symbollinien (z. B. Elektro-Symbole): Geometrie aus einer Grundrissansicht holen
        plan = plan_view()
        if plan is not None:
            vopt = DB.Options()
            vopt.View = plan
            walk_element(inst, vopt)
    # Anschlüsse (Rohr, Kanal, Elektro …)
    try:
        cm = inst.MEPModel.ConnectorManager if inst.MEPModel is not None else None
        if cm is not None:
            for c in cm.Connectors:
                text = u"Anschluss {}".format(c.Id)
                try:
                    if c.Shape == DB.ConnectorProfileType.Round:
                        text += u" Ø {:.0f} mm".format(c.Radius * 2 * MM)
                    elif c.Shape == DB.ConnectorProfileType.Rectangular:
                        text += u" {:.0f}×{:.0f} mm".format(c.Width * MM, c.Height * MM)
                except Exception:
                    pass
                add_snap(tinv.OfPoint(c.Origin), KIND_CONN, text)
    except Exception:
        pass
    add_snap(DB.XYZ.Zero, KIND_INSERT)
    return {"edges": edges, "meshes": meshes, "snaps": list(snaps.values()), "views": {}}


def view_geometry(data, view):
    """Für eine Ansicht: Dreiecke (Tiefe, Farbe, 3 Punkte) von hinten nach vorn sortiert,
    Kanten und Umrisslinien (2D). Umrisslinien sind die Stellen, an denen eine gekrümmte Fläche
    vom Betrachter wegdreht (z. B. die Längsseiten eines Rohrs) – ohne sie fehlt im Drahtmodell
    die Hälfte. Wird je Ansicht einmal berechnet und gemerkt."""
    if view in data["views"]:
        return data["views"][view]
    _, u, v, w = VIEWS[view]
    light = (-0.55, 0.55, 0.65)
    ln = math.sqrt(sum(c * c for c in light))
    lx, ly, lz = (c / ln for c in light)
    tris, sil = [], []
    for verts, idx, nrm, rgb in data["meshes"]:
        pv = [project(view, p[0], p[1], p[2]) for p in verts]
        facing = {}
        for (a, b, c), n in zip(idx, nrm):
            # Normale in Ansichtskoordinaten
            nu = n[0] * u[0] + n[1] * u[1] + n[2] * u[2]
            nv = n[0] * v[0] + n[1] * v[1] + n[2] * v[2]
            nw = n[0] * w[0] + n[1] * w[1] + n[2] * w[2]
            side = nw > 0
            for e in ((a, b), (b, c), (c, a)):
                key = (e[0], e[1]) if e[0] < e[1] else (e[1], e[0])
                facing.setdefault(key, []).append(side)
            if abs(nw) < 0.02:
                continue                            # steht senkrecht zum Betrachter
            if nw < 0:
                nu, nv, nw = -nu, -nv, -nw
            f = 0.35 + 0.75 * max(0.0, nu * lx + nv * ly + nw * lz)
            f = round(min(f, 1.0) * 12) / 12.0
            col = (int(rgb[0] * f), int(rgb[1] * f), int(rgb[2] * f))
            pa, pb, pc = pv[a], pv[b], pv[c]
            tris.append(((pa[2] + pb[2] + pc[2]) / 3.0, col,
                         pa[0], pa[1], pb[0], pb[1], pc[0], pc[1]))
        for (a, b), sides in facing.items():
            if len(sides) == 2 and sides[0] != sides[1]:
                sil.append((pv[a][0], pv[a][1], pv[b][0], pv[b][1]))
    tris.sort(key=lambda t: t[0])                   # von hinten nach vorn zeichnen
    segs = []
    for x1, y1, z1, x2, y2, z2 in data["edges"]:
        p, q = project(view, x1, y1, z1), project(view, x2, y2, z2)
        if abs(p[0] - q[0]) > 1e-9 or abs(p[1] - q[1]) > 1e-9:
            segs.append((p[0], p[1], q[0], q[1]))
    # Umrisslinien nur, wenn es keine Flächen gibt (schattiert zeichnen die Flächen den Umriss selbst;
    # die Linien würden sonst durch die Flächen hindurch sichtbar sein)
    res = {"tris": tris, "segs": segs if tris else segs + sil, "drawing": None}
    data["views"][view] = res
    return res


def shaded_drawing(tris):
    """Schattierte Ansicht als Vektorzeichnung (Einheit mm, y nach unten). Aufeinanderfolgende
    Dreiecke gleicher Farbe werden zu einer Figur zusammengefasst."""
    dg = DrawingGroup()
    run_col, geo, ctx = None, None, None
    brushes, pens = {}, {}
    # hauchdünne Umrandung in Flächenfarbe schließt die hellen Nähte zwischen den Dreiecken
    xs = [v for t in tris for v in (t[2], t[4], t[6])]
    ys = [v for t in tris for v in (t[3], t[5], t[7])]
    seam = max(max(xs) - min(xs), max(ys) - min(ys)) * MM / 600.0 if tris else 0.1

    def flush():
        if ctx is not None:
            ctx.Close()
            geo.Freeze()
            dg.Children.Add(GeometryDrawing(brushes[run_col], pens[run_col], geo))

    for t in tris:
        col = t[1]
        if col != run_col:
            flush()
            run_col = col
            if col not in brushes:
                b = SolidColorBrush(Color.FromRgb(col[0], col[1], col[2]))
                b.Freeze()
                brushes[col] = b
                p = Pen(b, seam)
                p.LineJoin = PenLineJoin.Round
                p.Freeze()
                pens[col] = p
            geo = StreamGeometry()
            geo.FillRule = FillRule.Nonzero
            ctx = geo.Open()
        ctx.BeginFigure(Point(t[2] * MM, -t[3] * MM), True, True)
        ctx.LineTo(Point(t[4] * MM, -t[5] * MM), True, False)
        ctx.LineTo(Point(t[6] * MM, -t[7] * MM), True, False)
    flush()
    dg.Freeze()
    return dg


def snap_text(s):
    return u"{}  ({:.0f} / {:.0f} / {:.0f} mm)".format(s[4], s[0] * MM, s[1] * MM, s[2] * MM)


EDGE_BRUSH = SolidColorBrush(Color.FromArgb(0x60, 0x20, 0x20, 0x20))

# Oberfläche im Firmen-Look (lib\tp_ui.py)
HEAD_BG = SOFT
VIEW_TIP = u"Klick: Ursprung · Mausrad drehen: Zoom · Mausrad gedrückt: verschieben"


def heading(value):
    return ui_text(value, 14, True)


class ViewPane(object):
    """Eine der vier Ansichten: schattiert, Zoom (Mausrad), Verschieben (Mausrad oder rechte Maustaste gedrückt ziehen),
    Ursprung-Wahl (Linksklick auf einen Fangpunkt). Der Ursprung gehört der Vorschau (owner) und
    wird in allen vier Ansichten gleichzeitig angezeigt."""
    MARGIN = 12.0

    def __init__(self, owner, view, pick=True):
        self.owner = owner
        self.view = view
        self.layers = []                    # je Bauteil: (Bild oder None, Kanten)
        self.proj = []
        self.fitted = False
        self.hover = None
        self.scale, self.ox, self.oy = 1.0, 0.0, 0.0
        self.pan_from = None
        self.pick = pick

        self.panel = DockPanel()
        self.panel.Margin = Thickness(2)
        cap = TextBlock()
        cap.Text = VIEWS[view][0]
        cap.Foreground = MUTED
        cap.FontSize = 11
        cap.Margin = Thickness(2, 0, 0, 1)
        DockPanel.SetDock(cap, Dock.Top)
        self.tip = VIEW_TIP if pick else u"Mausrad drehen: Zoom · Mausrad gedrückt: verschieben"
        self.canvas = Canvas()
        self.canvas.Background = Brushes.White
        self.canvas.ClipToBounds = True
        self.canvas.Cursor = Cursors.Cross if pick else Cursors.Arrow
        self.canvas.ToolTip = self.tip
        frame = Border()
        frame.BorderBrush = LINE
        frame.BorderThickness = Thickness(1)
        frame.CornerRadius = CornerRadius(3)
        frame.Child = self.canvas
        self.panel.Children.Add(cap)
        self.panel.Children.Add(frame)

        self.canvas.SizeChanged += lambda s, e: self.fit()
        if pick:
            self.canvas.MouseMove += self.on_move
            self.canvas.MouseLeftButtonDown += self.on_click
            self.canvas.MouseLeave += lambda s, e: self.set_hover(None)
        else:
            self.canvas.MouseMove += self.on_pan_move
        self.canvas.MouseWheel += self.on_wheel
        # Verschieben mit gedrücktem Mausrad (wie in Revit) oder rechter Maustaste
        self.canvas.MouseDown += self.on_pan_start
        self.canvas.MouseUp += self.on_pan_end

    def load(self, data, snaps, layers=None, keep_view=False):
        """data: ein Bauteil; oder layers: Liste (Daten, Deckkraft) für überlagerte Bauteile.
        keep_view: Ausschnitt behalten (beim Drehen bleibt Bauteil 1 so stehen)."""
        if layers is None:
            layers = [] if data is None else [(data, 1.0)]
        self.layers = []
        self.extent = None                  # sichtbare Geometrie (x0, x1, y0, y1) zum Einpassen
        for d, opacity in layers:
            vg = view_geometry(d, self.view)
            if vg.get("extent") is None:
                xs = [t[i] for t in vg["tris"] for i in (2, 4, 6)]
                ys = [t[i] for t in vg["tris"] for i in (3, 5, 7)]
                xs += [s[0] for s in vg["segs"]] + [s[2] for s in vg["segs"]]
                ys += [s[1] for s in vg["segs"]] + [s[3] for s in vg["segs"]]
                vg["extent"] = (min(xs), max(xs), min(ys), max(ys)) if xs else False
            ext = vg["extent"]
            if ext:
                if self.extent is None:
                    self.extent = ext
                else:
                    e0 = self.extent
                    self.extent = (min(e0[0], ext[0]), max(e0[1], ext[1]),
                                   min(e0[2], ext[2]), max(e0[3], ext[3]))
            img = None
            if vg["tris"]:
                if vg.get("drawing") is None:
                    vg["drawing"] = shaded_drawing(vg["tris"])
                im = Image()
                im.Source = DrawingImage(vg["drawing"])
                im.Stretch = System.Windows.Media.Stretch.None
                im.IsHitTestVisible = False
                im.Opacity = opacity
                # ohne Kantenglättung: sonst schimmern helle Nähte zwischen den Dreiecken durch
                RenderOptions.SetEdgeMode(im, EdgeMode.Aliased)
                b = vg["drawing"].Bounds
                img = (im, b.Left, b.Top)
            self.layers.append((img, vg["segs"]))
        proj = []
        for s in snaps:
            p = project(self.view, s[0], s[1], s[2])
            proj.append((p[0], p[1], p[2], s))
        proj.sort(key=lambda t: -t[2])              # vordere Punkte zuerst (gewinnen beim Fangen)
        self.proj = proj
        self.hover = None
        if keep_view and self.fitted:
            self.draw()
        else:
            self.fit()

    def fit(self):
        w, h = self.canvas.ActualWidth, self.canvas.ActualHeight
        if w < 10 or h < 10:
            return
        # immer auf das sichtbare Bauteil einpassen, egal wo der Familienursprung liegt;
        # Fangpunkte nur, wenn es keine Geometrie gibt
        ext = getattr(self, "extent", None)
        if not ext and self.proj:
            xs = [p[0] for p in self.proj]
            ys = [p[1] for p in self.proj]
            ext = (min(xs), max(xs), min(ys), max(ys))
        self.fitted = bool(ext)
        if not ext:
            self.scale, self.ox, self.oy = 1.0, w / 2.0, h / 2.0
        else:
            x0, x1, y0, y1 = ext
            if x1 - x0 < 1e-3 and y1 - y0 < 1e-3:       # nur ein Punkt: festen Ausschnitt zeigen
                x0, x1, y0, y1 = x0 - 0.5, x1 + 0.5, y0 - 0.5, y1 + 0.5
            dx, dy = max(x1 - x0, 1e-3), max(y1 - y0, 1e-3)
            self.scale = min((w - 2 * self.MARGIN) / dx, (h - 2 * self.MARGIN) / dy)
            self.ox = w / 2.0 - (x0 + x1) / 2.0 * self.scale
            self.oy = h / 2.0 + (y0 + y1) / 2.0 * self.scale
        self.draw()

    def to_screen(self, x, y):
        return Point(self.ox + x * self.scale, self.oy - y * self.scale)

    def snap_screen(self, s):
        p = project(self.view, s[0], s[1], s[2])
        return self.to_screen(p[0], p[1])

    def marker(self, pt, size, stroke, thick=1.5):
        el = Ellipse()
        el.Width = el.Height = size
        el.Stroke = stroke
        el.StrokeThickness = thick
        Canvas.SetLeft(el, pt.X - size / 2.0)
        Canvas.SetTop(el, pt.Y - size / 2.0)
        el.IsHitTestVisible = False
        self.canvas.Children.Add(el)

    def cross(self, pt, size, stroke, thick=1.5):
        for dx, dy in ((size, 0), (0, size)):
            ln = Line()
            ln.X1, ln.Y1, ln.X2, ln.Y2 = pt.X - dx, pt.Y - dy, pt.X + dx, pt.Y + dy
            ln.Stroke = stroke
            ln.StrokeThickness = thick
            ln.IsHitTestVisible = False
            self.canvas.Children.Add(ln)

    def draw(self):
        self.canvas.Children.Clear()
        for img_info, segs in self.layers:
            if img_info is not None:
                img, bx, by = img_info
                s = self.scale / MM                 # Bildschirmpunkte je mm
                img.RenderTransform = MatrixTransform(s, 0, 0, s, self.ox + s * bx, self.oy + s * by)
                self.canvas.Children.Add(img)
            if segs:
                geo = StreamGeometry()
                ctx = geo.Open()
                for x1, y1, x2, y2 in segs:
                    ctx.BeginFigure(self.to_screen(x1, y1), False, False)
                    ctx.LineTo(self.to_screen(x2, y2), True, False)
                ctx.Close()
                geo.Freeze()
                path = Path()
                path.Data = geo
                if img_info is not None:
                    path.Stroke = EDGE_BRUSH        # dünne, halbtransparente Kanten
                    path.StrokeThickness = 0.6
                else:
                    path.Stroke = Brushes.DimGray   # nur 2D-Symbollinien vorhanden
                    path.StrokeThickness = 0.8
                path.IsHitTestVisible = False
                self.canvas.Children.Add(path)
        for x, y, _, s in self.proj:
            pt = self.to_screen(x, y)
            if s[3] == KIND_CONN:
                self.marker(pt, 9, Brushes.RoyalBlue)
            elif s[3] == KIND_INSERT:
                self.cross(pt, 6, Brushes.ForestGreen)
        if self.hover is not None:
            self.marker(self.snap_screen(self.hover), 14, Brushes.Orange, thick=2)
        origin = self.owner.origin
        if origin is not None and self.layers:
            pt = self.snap_screen(origin)
            self.marker(pt, 16, Brushes.Red, thick=2.5)
            self.cross(pt, 11, Brushes.Red, thick=1.5)

    def nearest(self, pos):
        best, best_d = None, SNAP_PX
        for x, y, _, s in self.proj:
            pt = self.to_screen(x, y)
            d = math.hypot(pt.X - pos.X, pt.Y - pos.Y)
            if s[3] in (KIND_CONN, KIND_INSERT):
                d -= 4.0            # Anschlüsse und Einfügepunkt bevorzugen
            elif s[3] == KIND_CENTER:
                d -= 2.0
            if d < best_d:
                best, best_d = s, d
        return best

    def set_hover(self, s):
        if s is not self.hover:
            self.hover = s
            self.draw()
            self.canvas.ToolTip = snap_text(s) if s is not None else self.tip

    def on_move(self, sender, e):
        pos = e.GetPosition(self.canvas)
        if self.pan_from is not None:
            self.ox += pos.X - self.pan_from.X
            self.oy += pos.Y - self.pan_from.Y
            self.pan_from = pos
            self.draw()
            return
        self.set_hover(self.nearest(pos))

    def on_pan_move(self, sender, e):
        if self.pan_from is not None:
            pos = e.GetPosition(self.canvas)
            self.ox += pos.X - self.pan_from.X
            self.oy += pos.Y - self.pan_from.Y
            self.pan_from = pos
            self.draw()

    def on_click(self, sender, e):
        s = self.nearest(e.GetPosition(self.canvas))
        if s is not None:
            self.owner.set_origin(s)

    def on_wheel(self, sender, e):
        pos = e.GetPosition(self.canvas)
        f = 1.2 if e.Delta > 0 else 1 / 1.2
        self.ox = pos.X - (pos.X - self.ox) * f
        self.oy = pos.Y - (pos.Y - self.oy) * f
        self.scale *= f
        self.draw()

    def on_pan_start(self, sender, e):
        if e.ChangedButton not in (MouseButton.Middle, MouseButton.Right):
            return
        self.pan_from = e.GetPosition(self.canvas)
        self.canvas.CaptureMouse()
        self.canvas.Cursor = Cursors.SizeAll
        e.Handled = True

    def on_pan_end(self, sender, e):
        if e.ChangedButton not in (MouseButton.Middle, MouseButton.Right) or self.pan_from is None:
            return
        self.pan_from = None
        self.canvas.ReleaseMouseCapture()
        self.canvas.Cursor = Cursors.Cross if self.pick else Cursors.Arrow
        e.Handled = True


class Preview(object):
    """Vier Ansichten im Quadrat mit gemeinsamem, räumlichem Ursprung."""

    def __init__(self, title):
        self.data = None
        self.snaps = []
        self.origin = None
        self.on_change = None               # bei neuem Typ (True) oder Ursprung (False)

        self.panel = DockPanel()
        top = DockPanel()
        top.Margin = Thickness(0, 0, 0, 4)
        DockPanel.SetDock(top, Dock.Top)
        fit_btn = small_button(u"Einpassen")
        reset_btn = small_button(u"Einfügepunkt", u"Ursprung = Einfügepunkt der Familie")
        DockPanel.SetDock(fit_btn, Dock.Right)
        DockPanel.SetDock(reset_btn, Dock.Right)
        top.Children.Add(fit_btn)
        top.Children.Add(reset_btn)
        top.Children.Add(heading(title))

        self.label = TextBlock()
        self.label.Foreground = MUTED
        self.label.TextTrimming = TextTrimming.CharacterEllipsis
        self.label.Margin = Thickness(0, 4, 0, 0)
        DockPanel.SetDock(self.label, Dock.Bottom)

        grid = Grid()
        for _ in range(2):
            cd = ColumnDefinition()
            cd.Width = GridLength(1, GridUnitType.Star)
            grid.ColumnDefinitions.Add(cd)
            rd = RowDefinition()
            rd.Height = GridLength(1, GridUnitType.Star)
            grid.RowDefinitions.Add(rd)
        self.panes = []
        for i in range(len(VIEWS)):
            pane = ViewPane(self, i)
            Grid.SetRow(pane.panel, i // 2)
            Grid.SetColumn(pane.panel, i % 2)
            grid.Children.Add(pane.panel)
            self.panes.append(pane)

        self.panel.Children.Add(top)
        self.panel.Children.Add(self.label)
        self.panel.Children.Add(grid)

        fit_btn.Click += lambda s, e: [p.fit() for p in self.panes]
        reset_btn.Click += lambda s, e: self.reset_origin()
        self.show(None)

    def show(self, data):
        self.data = data
        if data is None:
            self.snaps = []
            self.origin = None
            self.label.Text = u"Typ in der Liste wählen"
        else:
            self.snaps = data["snaps"]
            self.origin = next((s for s in self.snaps if s[3] == KIND_INSERT), None)
            self.update_label()
        for p in self.panes:
            p.load(data, self.snaps)
        if self.on_change is not None:
            self.on_change(True)

    def set_origin(self, s):
        self.origin = s
        self.update_label()
        for p in self.panes:
            p.draw()
        if self.on_change is not None:
            self.on_change(False)

    def reset_origin(self):
        self.set_origin(next((s for s in self.snaps if s[3] == KIND_INSERT), None))

    def update_label(self):
        if self.origin is not None:
            self.label.Text = u"Ursprung: " + snap_text(self.origin)

    def origin_xyz(self):
        if self.origin is None:
            return DB.XYZ.Zero
        return DB.XYZ(self.origin[0], self.origin[1], self.origin[2])


OLD_RGB = (75, 125, 135)      # bisheriges Bauteil in der Vorschau (Petrol)
NEW_RGB = (98, 222, 58)       # neues Bauteil in der Vorschau (Firmengrün)


def tinted(data, rgb, tr=None):
    """Kopie der Geometrie in einer Farbe, auf Wunsch mit einem Transform verschoben/gedreht."""
    if tr is None:
        m = None
    else:
        bx, by, bz, o = tr.BasisX, tr.BasisY, tr.BasisZ, tr.Origin
        m = (bx.X, by.X, bz.X, o.X, bx.Y, by.Y, bz.Y, o.Y, bx.Z, by.Z, bz.Z, o.Z)

    def P(p, w=1.0):
        if m is None:
            return tuple(p)
        x, y, z = p
        return (m[0] * x + m[1] * y + m[2] * z + m[3] * w,
                m[4] * x + m[5] * y + m[6] * z + m[7] * w,
                m[8] * x + m[9] * y + m[10] * z + m[11] * w)

    meshes = [([P(v) for v in verts], idx, [P(n, 0.0) for n in nrm], rgb)
              for verts, idx, nrm, _ in data["meshes"]]
    edges = [P(e[0:3]) + P(e[3:6]) for e in data["edges"]]
    snaps = [P(s[0:3]) + tuple(s[3:]) for s in data["snaps"]]
    return {"edges": edges, "meshes": meshes, "snaps": snaps, "views": {}}


# Drehknöpfe: (Ansicht, Achse in Koordinaten des bisherigen Bauteils); ↺ = gegen den Uhrzeigersinn,
# so wie man in der jeweiligen Ansicht draufschaut.
ROT_AXES = [(u"Draufsicht", DB.XYZ.BasisZ), (u"Vorne", DB.XYZ(0, -1, 0)), (u"Rechts", DB.XYZ.BasisX)]


def swatch(rgb, text):
    sp = StackPanel()
    sp.Orientation = Orientation.Horizontal
    sp.Margin = Thickness(12, 0, 0, 0)
    box = Border()
    box.Width = box.Height = 11
    box.CornerRadius = CornerRadius(2)
    box.Background = SolidColorBrush(Color.FromRgb(rgb[0], rgb[1], rgb[2]))
    box.VerticalAlignment = VerticalAlignment.Center
    box.Margin = Thickness(0, 0, 4, 0)
    t = TextBlock()
    t.Text = text
    t.Foreground = MUTED
    t.VerticalAlignment = VerticalAlignment.Center
    sp.Children.Add(box)
    sp.Children.Add(t)
    return sp


class Overlay(object):
    """Beide Bauteile übereinander, Ursprünge aufeinander. Bauteil 1 bleibt stehen, Bauteil 2 lässt
    sich drehen. Die Drehung gilt relativ zu Bauteil 1 und wird beim Ersetzen bei jedem Exemplar
    in dessen eigener Lage angewendet (auch gekippt, z. B. in der Wand)."""

    def __init__(self):
        self.src = self.tgt = None
        self.p_src = self.p_tgt = DB.XYZ.Zero
        self.rot = DB.Transform.Identity
        self.steps = []
        self.origin = None
        self._src_tinted = (None, None)

        self.panel = DockPanel()
        top = DockPanel()
        top.Margin = Thickness(0, 0, 0, 4)
        DockPanel.SetDock(top, Dock.Top)

        tools = StackPanel()
        tools.Orientation = Orientation.Horizontal
        DockPanel.SetDock(tools, Dock.Right)
        cap = TextBlock()
        cap.Text = u"Neu drehen"
        cap.VerticalAlignment = VerticalAlignment.Center
        cap.Margin = Thickness(0, 0, 6, 0)
        tools.Children.Add(cap)
        self.angle = TextBox()
        self.angle.Text = u"90"
        self.angle.Width = 36
        self.angle.VerticalContentAlignment = VerticalAlignment.Center
        self.angle.HorizontalContentAlignment = HorizontalAlignment.Right
        tools.Children.Add(self.angle)
        deg = TextBlock()
        deg.Text = u"°"
        deg.VerticalAlignment = VerticalAlignment.Center
        deg.Margin = Thickness(2, 0, 8, 0)
        tools.Children.Add(deg)
        for k, (text, axis) in enumerate(ROT_AXES):
            grp = Border()
            grp.BorderBrush = LINE
            grp.BorderThickness = Thickness(1)
            grp.CornerRadius = CornerRadius(4)
            grp.Padding = Thickness(6, 1, 2, 1)
            grp.Margin = Thickness(0, 0, 6, 0)
            sp = StackPanel()
            sp.Orientation = Orientation.Horizontal
            lbl = TextBlock()
            lbl.Text = text
            lbl.Foreground = MUTED
            lbl.VerticalAlignment = VerticalAlignment.Center
            lbl.Margin = Thickness(0, 0, 4, 0)
            sp.Children.Add(lbl)
            for sign, sym in ((1, u"↺"), (-1, u"↻")):
                b = small_button(sym, u"{} {}".format(text, u"gegen den Uhrzeigersinn" if sign > 0
                                                       else u"im Uhrzeigersinn"))
                b.FontSize = 13
                b.Margin = Thickness(2, 0, 0, 0)
                b.Click += (lambda kk, ss: (lambda s, e: self.rotate(kk, ss)))(k, sign)
                sp.Children.Add(b)
            grp.Child = sp
            tools.Children.Add(grp)
        reset = small_button(u"Zurücksetzen", u"Drehung zurücksetzen")
        reset.Click += lambda s, e: self.reset_rotation()
        tools.Children.Add(reset)
        fit_btn = small_button(u"Einpassen")
        fit_btn.Click += lambda s, e: [p.fit() for p in self.panes]
        tools.Children.Add(fit_btn)
        top.Children.Add(tools)

        left = StackPanel()
        left.Orientation = Orientation.Horizontal
        left.Children.Add(heading(u"Vorschau"))
        left.Children.Add(swatch(OLD_RGB, u"bisher"))
        left.Children.Add(swatch(NEW_RGB, u"neu"))
        self.label = TextBlock()
        self.label.Foreground = MUTED
        self.label.VerticalAlignment = VerticalAlignment.Center
        self.label.Margin = Thickness(16, 0, 0, 0)
        left.Children.Add(self.label)
        top.Children.Add(left)

        grid = Grid()
        self.panes = []
        for i in range(len(VIEWS)):
            cd = ColumnDefinition()
            cd.Width = GridLength(1, GridUnitType.Star)
            grid.ColumnDefinitions.Add(cd)
            pane = ViewPane(self, i, pick=False)
            Grid.SetColumn(pane.panel, i)
            grid.Children.Add(pane.panel)
            self.panes.append(pane)

        self.panel.Children.Add(top)
        self.panel.Children.Add(grid)
        self.update_label()

    def set(self, src, p_src, tgt, p_tgt, refit=True):
        self.src, self.p_src, self.tgt, self.p_tgt = src, p_src, tgt, p_tgt
        self.refresh(refit)

    def transform(self):
        """Familienkoordinaten Bauteil 2 -> Familienkoordinaten Bauteil 1."""
        return (DB.Transform.CreateTranslation(self.p_src).Multiply(self.rot)
                .Multiply(DB.Transform.CreateTranslation(self.p_tgt.Negate())))

    def refresh(self, refit=False):
        if self.src is None or self.tgt is None:
            self.origin = None
            for p in self.panes:
                p.load(None, [])
            return
        if self._src_tinted[0] is not self.src:
            self._src_tinted = (self.src, tinted(self.src, OLD_RGB))
            refit = True
        b = tinted(self.tgt, NEW_RGB, self.transform())
        self.origin = (self.p_src.X, self.p_src.Y, self.p_src.Z, KIND_INSERT, u"Ursprung")
        for p in self.panes:
            p.load(None, [], layers=[(self._src_tinted[1], 1.0), (b, 0.6)], keep_view=not refit)

    def rotate(self, k, sign):
        try:
            a = float((self.angle.Text or u"").replace(u",", u".")) * sign
        except ValueError:
            ui.alert(u"Winkel in Grad eingeben, z. B. 90.")
            return
        self.rot = DB.Transform.CreateRotation(ROT_AXES[k][1], math.radians(a)).Multiply(self.rot)
        self.steps.append(u"{} {:+g}°".format(ROT_AXES[k][0], a))
        self.update_label()
        self.refresh()

    def reset_rotation(self, redraw=True):
        self.rot = DB.Transform.Identity
        self.steps = []
        self.update_label()
        if redraw:
            self.refresh()

    def update_label(self):
        self.label.Text = (u"Drehung: " + u", ".join(self.steps)) if self.steps else u""

    def rotation_text(self):
        return u", ".join(self.steps) if self.steps else u"keine"


# ---------------------------------------------------------------- Auswahlliste
class TypeList(object):
    """Liste mit Suchfeld und grau hinterlegten, auf- und zuklappbaren Gewerk-Überschriften."""

    def __init__(self, title, entries, show_full, on_select):
        self.entries = entries
        self.show_full = show_full
        self.on_select = on_select
        self.selected = None
        self.groups = []
        for group, _, _, _ in entries:
            if group not in self.groups:
                self.groups.append(group)
        self.collapsed = set()
        self.header_brush = HEAD_BG

        self.panel = DockPanel()
        head = TextBlock()
        head.Text = title
        head.Foreground = MUTED
        head.TextTrimming = TextTrimming.CharacterEllipsis
        head.Margin = Thickness(0, 0, 0, 4)
        DockPanel.SetDock(head, Dock.Top)
        tools = DockPanel()
        tools.Margin = Thickness(0, 0, 0, 4)
        DockPanel.SetDock(tools, Dock.Top)
        for text, tip, close in ((u"▶", u"Alle zuklappen", True), (u"▼", u"Alle aufklappen", False)):
            b = small_button(text, tip)
            DockPanel.SetDock(b, Dock.Right)
            b.Click += (lambda c: (lambda s, e: self.set_all(c)))(close)
            tools.Children.Add(b)
        self.search = TextBox()
        self.search.Padding = Thickness(4, 2, 4, 2)
        self.search.BorderBrush = LINE
        self.search.ToolTip = u"Suchen"
        tools.Children.Add(self.search)
        self.lb = ListBox()
        self.lb.BorderBrush = LINE
        self.panel.Children.Add(head)
        self.panel.Children.Add(tools)
        self.panel.Children.Add(self.lb)

        self.search.TextChanged += lambda s, e: self.fill()
        self.lb.SelectionChanged += self.selection_changed
        self.fill()

    def toggle(self, group):
        if group in self.collapsed:
            self.collapsed.discard(group)
        else:
            self.collapsed.add(group)
        self.fill()

    def set_all(self, close):
        self.collapsed.clear()
        if close:
            self.collapsed.update(self.groups)
        self.fill()

    def make_header(self, group, count, first):
        arrow = u"▶" if group in self.collapsed else u"▼"
        box = Border()
        box.Background = self.header_brush
        box.CornerRadius = CornerRadius(3)
        box.Padding = Thickness(6, 3, 6, 3)
        box.Cursor = Cursors.Hand
        caption = TextBlock()
        caption.Text = u"{}  {}   ({})".format(arrow, group, count)
        caption.FontWeight = FontWeights.SemiBold
        box.Child = caption
        box.MouseLeftButtonDown += lambda s, e: (self.toggle(group), setattr(e, "Handled", True))
        header = ListBoxItem()
        header.Content = box
        header.HorizontalContentAlignment = HorizontalAlignment.Stretch
        header.Focusable = False
        header.Margin = Thickness(0, 0 if first else 8, 0, 2)
        return header

    def fill(self):
        query = (self.search.Text or u"").strip().lower()
        self.lb.Items.Clear()
        visible = {}
        for group, full, short, value in self.entries:
            if query and query not in full.lower() and query not in group.lower():
                continue
            visible.setdefault(group, []).append((full if self.show_full else short, full, value))
        first = True
        for group in self.groups:
            if group not in visible:
                continue
            self.lb.Items.Add(self.make_header(group, len(visible[group]), first))
            first = False
            if group in self.collapsed and not query:      # beim Suchen immer alles zeigen
                continue
            for text, full, value in visible[group]:
                item = ListBoxItem()
                item.Content = text
                item.ToolTip = full
                item.Tag = value
                item.Padding = Thickness(16, 1, 4, 1)
                self.lb.Items.Add(item)
                if value == self.selected:
                    item.IsSelected = True

    def selection_changed(self, sender, e):
        item = self.lb.SelectedItem
        if item is not None and item.Tag is not None and item.Tag != self.selected:
            self.selected = item.Tag
            self.on_select(item.Tag)


# ---------------------------------------------------------------- Hauptfenster
def pick_types(src_title, src_entries, tgt_title, tgt_entries, placed_project):
    """Fenster: oben „Bisher“ und „Neu“ (je Liste + vier Ansichten), darunter die Vorschau.
    Gibt (QuellId, ZielId, Ursprung alt, Ursprung neu, Höhe angleichen, Ursprungs-Fangpunkte,
    Drehung, Drehtext) oder None zurück."""
    cache = {}

    def data_for(sid):
        if sid not in cache:
            cache[sid] = preview_data(doc.GetElement(sid), placed_project[sid][0])
        return cache[sid]

    root = DockPanel()

    # untere Leiste: Optionen links, Knöpfe rechts
    bar = DockPanel()
    bar.Margin = Thickness(2, 10, 2, 0)
    DockPanel.SetDock(bar, Dock.Bottom)
    buttons = StackPanel()
    buttons.Orientation = Orientation.Horizontal
    DockPanel.SetDock(buttons, Dock.Right)
    cancel_btn = ui_button(u"Abbrechen", width=110)
    cancel_btn.IsCancel = True
    ok_btn = ui_button(u"Ersetzen", primary=True, width=130)
    ok_btn.IsEnabled = False
    buttons.Children.Add(cancel_btn)
    buttons.Children.Add(ok_btn)
    opts = StackPanel()
    opts.Orientation = Orientation.Horizontal
    full_cb = CheckBox()
    full_cb.Content = u"Volle Typnamen"
    full_cb.IsChecked = bool(cfg.get_option("show_full_names", False))
    full_cb.VerticalAlignment = VerticalAlignment.Center
    full_cb.Margin = Thickness(0, 0, 20, 0)
    z_cb = CheckBox()
    z_cb.Content = u"Höhe angleichen"
    z_cb.ToolTip = (u"An: Ursprünge liegen räumlich genau aufeinander.\n"
                    u"Aus: nur in der Ebene des Bauteils, die Höhe bleibt.")
    z_cb.IsChecked = bool(cfg.get_option("align_3d", True))
    z_cb.VerticalAlignment = VerticalAlignment.Center
    opts.Children.Add(full_cb)
    opts.Children.Add(z_cb)
    bar.Children.Add(buttons)
    bar.Children.Add(opts)

    previews = [Preview(u"Ansichten"), Preview(u"Ansichten")]
    overlay = Overlay()
    state = {"src": None, "tgt": None}

    def overlay_changed(new_type):
        if new_type:
            overlay.reset_rotation(redraw=False)    # neuer Typ: Drehung neu festlegen
        overlay.set(previews[0].data, previews[0].origin_xyz(), previews[1].data,
                    previews[1].origin_xyz(), refit=new_type)

    for p in previews:
        p.on_change = overlay_changed

    def update_ok():
        same = state["src"] is not None and state["src"] == state["tgt"]
        ok_btn.IsEnabled = state["src"] is not None and state["tgt"] is not None and not same
        ok_btn.ToolTip = u"Bisher und neu sind derselbe Typ." if same else None

    def selector(side, key):
        def on_select(sid):
            state[key] = sid
            win.Cursor = Cursors.Wait
            try:
                previews[side].show(data_for(sid))
            finally:
                win.Cursor = None
            update_ok()
        return on_select

    show_full = bool(full_cb.IsChecked)
    lists = [TypeList(src_title, src_entries, show_full, selector(0, "src")),
             TypeList(tgt_title, tgt_entries, show_full, selector(1, "tgt"))]

    def side_card(title, lst, prev):
        g = Grid()
        for w in (1.0, 1.25):
            cd = ColumnDefinition()
            cd.Width = GridLength(w, GridUnitType.Star)
            g.ColumnDefinitions.Add(cd)
        Grid.SetColumn(lst.panel, 0)
        Grid.SetColumn(prev.panel, 1)
        prev.panel.Margin = Thickness(10, 0, 0, 0)
        g.Children.Add(lst.panel)
        g.Children.Add(prev.panel)
        dp = DockPanel()
        h = heading(title)
        h.FontSize = 16
        h.Margin = Thickness(0, 0, 0, 6)
        DockPanel.SetDock(h, Dock.Top)
        dp.Children.Add(h)
        dp.Children.Add(g)
        return card(dp)

    arrow = TextBlock()
    arrow.Text = u"➜"
    arrow.FontSize = 26
    arrow.Foreground = GREEN
    arrow.VerticalAlignment = VerticalAlignment.Center
    arrow.Margin = Thickness(8, 0, 8, 0)

    top = Grid()
    for w in (1.0, None, 1.0):
        cd = ColumnDefinition()
        cd.Width = GridLength(1, GridUnitType.Auto) if w is None else GridLength(w, GridUnitType.Star)
        top.ColumnDefinitions.Add(cd)
    for i, c in enumerate([side_card(u"Bisher", lists[0], previews[0]), arrow,
                           side_card(u"Neu", lists[1], previews[1])]):
        Grid.SetColumn(c, i)
        top.Children.Add(c)

    main = Grid()
    for h in (3.0, 2.0):
        rd = RowDefinition()
        rd.Height = GridLength(h, GridUnitType.Star)
        main.RowDefinitions.Add(rd)
    ov = card(overlay.panel)
    ov.Margin = Thickness(0, 10, 0, 0)
    Grid.SetRow(top, 0)
    Grid.SetRow(ov, 1)
    main.Children.Add(top)
    main.Children.Add(ov)

    root.Children.Add(bar)
    root.Children.Add(main)
    win = ui.window(root, 1600, 1000)

    def full_changed(sender, e):
        cfg.show_full_names = bool(full_cb.IsChecked)
        script.save_config()
        for l in lists:
            l.show_full = bool(full_cb.IsChecked)
            l.fill()

    result = [None]

    def accept(sender, e):
        cfg.align_3d = bool(z_cb.IsChecked)
        script.save_config()
        result[0] = (state["src"], state["tgt"], previews[0].origin_xyz(), previews[1].origin_xyz(),
                     bool(z_cb.IsChecked), previews[0].origin, previews[1].origin,
                     overlay.rot, overlay.rotation_text())
        win.Close()

    full_cb.Checked += full_changed
    full_cb.Unchecked += full_changed
    ok_btn.Click += accept
    win.Loaded += lambda s, e: lists[0].search.Focus()
    win.ShowDialog()
    return result[0]


# ---------------------------------------------------------------- Ersetzen
class WarningSwallower(DB.IFailuresPreprocessor):
    """Unterdrueckt Warnungen. Bei echten Fehlern wird ohne Revit-Dialog zurueckgerollt
    und der Fehlertext gemerkt, damit das Skript ehrlich 'nichts geaendert' meldet."""
    def __init__(self):
        self.errors = []
        self.deleted_dims = []   # (Id, Ansichtsname) der geloeschten Bemassungen

    def PreprocessFailures(self, fa):
        fdoc = fa.GetDocument()
        has_error = False
        resolved = False
        for f in fa.GetFailureMessages():
            if f.GetSeverity() == DB.FailureSeverity.Warning:
                fa.DeleteWarning(f)
                continue
            # Bemassungen, deren Referenzen ungueltig wurden -> loeschen (wie "Elemente loeschen" in Revit)
            els = [fdoc.GetElement(i) for i in f.GetFailingElementIds()]
            els = [e for e in els if e is not None]
            if els and all(isinstance(e, DB.Dimension) for e in els) \
                    and f.HasResolutionOfType(DB.FailureResolutionType.DeleteElements):
                for e in els:
                    ov = fdoc.GetElement(e.OwnerViewId)
                    self.deleted_dims.append((id_int(e.Id), ov.Name if ov else u"-"))
                f.SetCurrentResolutionType(DB.FailureResolutionType.DeleteElements)
                fa.ResolveFailure(f)
                resolved = True
            else:
                has_error = True
                self.errors.append(f.GetDescriptionText())
        if has_error:
            return DB.FailureProcessingResult.ProceedWithRollBack
        if resolved:
            return DB.FailureProcessingResult.ProceedWithCommit
        return DB.FailureProcessingResult.Continue


def get_level(inst):
    if inst.LevelId != DB.ElementId.InvalidElementId:
        return doc.GetElement(inst.LevelId)
    for bip in (DB.BuiltInParameter.INSTANCE_SCHEDULE_ONLY_LEVEL_PARAM,
                DB.BuiltInParameter.FAMILY_LEVEL_PARAM,
                DB.BuiltInParameter.INSTANCE_REFERENCE_LEVEL_PARAM):
        p = inst.get_Parameter(bip)
        if p and p.AsElementId() != DB.ElementId.InvalidElementId:
            return doc.GetElement(p.AsElementId())
    if isinstance(inst.Host, DB.Level):
        return inst.Host
    if scope_view and getattr(view, "GenLevel", None):
        return view.GenLevel
    # naechste Ebene unterhalb des Einfuegepunkts
    z = inst.Location.Point.Z
    levels = sorted(DB.FilteredElementCollector(doc).OfClass(DB.Level), key=lambda l: l.Elevation)
    below = [l for l in levels if l.Elevation <= z + 1e-6]
    return below[-1] if below else levels[0]


def set_height(inst, level, z):
    """Setzt den Versatz so, dass der Einfuegepunkt auf absoluter Hoehe z liegt."""
    for bip in (DB.BuiltInParameter.INSTANCE_FREE_HOST_OFFSET_PARAM,
                DB.BuiltInParameter.INSTANCE_ELEVATION_PARAM):
        p = inst.get_Parameter(bip)
        if p and not p.IsReadOnly:
            p.Set(z - level.Elevation)
            return True
    return False


def _rotate(inst, pivot, axis, ang):
    if abs(ang) > 1e-9 and axis.GetLength() > 1e-9:
        line = DB.Line.CreateBound(pivot, pivot + axis.Normalize())
        DB.ElementTransformUtils.RotateElement(doc, inst.Id, line, ang)
        doc.Regenerate()


def orient_like(inst, old_tr, pivot):
    """Neues Exemplar räumlich so drehen wie das alte – auch gekippt (z. B. ein T-Stück, das flach
    in der Wand statt auf dem Boden liegt). Was Revit nicht zulässt (z. B. ebenenbasierte Familien
    kippen), fällt in check() auf."""
    orient_to(inst, old_tr.BasisX, old_tr.BasisZ, pivot)


def apply_rotation(new, old_tr, rot, p_tgt):
    """Zusätzliche Drehung aus der Vorschau anwenden. rot gilt in den Koordinaten des bisherigen
    Bauteils; über dessen Lage (old_tr) wird sie für jedes Exemplar in die Welt übertragen – ein
    Bogen in der Wand wird also genauso gedreht wie einer auf dem Boden."""
    xt = old_tr.OfVector(rot.BasisX).Normalize()
    zt = old_tr.OfVector(rot.BasisZ).Normalize()
    orient_to(new, xt, zt, new.GetTransform().OfPoint(p_tgt))
    tn = new.GetTransform()
    err = max(_angle(tn.BasisX, xt), _angle(tn.BasisZ, zt))
    if err > TOL_ROT_DEG:
        raise Exception(u"Drehung aus der Vorschau nicht möglich (Abweichung {:.1f}°), z. B. weil "
                        u"Revit diese Familie nicht kippen lässt".format(err))


def orient_to(inst, xo, zo, pivot):
    """Exemplar so drehen, dass seine x- und z-Achse auf xo und zo zeigen: erst z, dann x."""
    try:
        zn = inst.GetTransform().BasisZ
        dot = max(-1.0, min(1.0, zn.DotProduct(zo)))
        if dot < 1 - 1e-9:
            axis = zn.CrossProduct(zo)
            if axis.GetLength() < 1e-9:                 # genau umgedreht
                axis = inst.GetTransform().BasisX
            _rotate(inst, pivot, axis, math.acos(dot))
        xn = inst.GetTransform().BasisX
        ang = math.atan2(xn.CrossProduct(xo).DotProduct(zo), xn.DotProduct(xo))
        _rotate(inst, pivot, zo, ang)
    except Exception:
        pass


def copy_basic_params(src, dst):
    for bip in (DB.BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS,
                DB.BuiltInParameter.ALL_MODEL_MARK):
        ps, pd = src.get_Parameter(bip), dst.get_Parameter(bip)
        if ps and pd and ps.HasValue and not pd.IsReadOnly:
            try:
                pd.Set(ps.AsString() or u"")
            except Exception:
                pass


def _angle(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, a.DotProduct(b)))))


def check(new, p_old, old_tr):
    """Lage und räumliche Ausrichtung (Bauteil-x- und z-Achse) mit dem alten Exemplar vergleichen."""
    q = new.Location.Point
    dev = q.DistanceTo(p_old) * MM
    tn = new.GetTransform()
    rot = max(_angle(tn.BasisX, old_tr.BasisX), _angle(tn.BasisZ, old_tr.BasisZ))
    if dev > TOL_POS_MM or rot > TOL_ROT_DEG:
        tilted = _angle(old_tr.BasisZ, DB.XYZ.BasisZ) > TOL_ROT_DEG
        raise Exception(u"Abweichung {:.1f} mm / {:.1f}°{}".format(
            dev, rot, u" (altes Bauteil ist gekippt, Revit lässt diese Lage für die neue Familie "
                      u"nicht zu)" if tilted and rot > TOL_ROT_DEG else u""))


def replace_one(old, target):
    """Gibt (Methode, neue ElementId) zurueck oder wirft eine Exception."""
    # 1) gleiche Kategorie + gleiche Platzierungsart -> Typwechsel
    #    (Host, Stromkreise, Beschriftungen und Element-ID bleiben erhalten).
    #    Eigene SubTransaction: ein inkompatibler Typwechsel meldet seinen Fehler sonst
    #    erst beim Commit und verwirft dann die ganze Transaktion.
    same_cat = old.Category and target.Category and old.Category.Id == target.Category.Id
    same_place = old.Symbol.Family.FamilyPlacementType == target.Family.FamilyPlacementType
    if same_cat and same_place:
        st = DB.SubTransaction(doc)
        st.Start()
        try:
            old.ChangeTypeId(target.Id)
            doc.Regenerate()
            if old.GetTypeId() == target.Id:
                st.Commit()
                return u"Typwechsel", old.Id
            st.RollBack()
        except Exception:
            if st.HasStarted() and not st.HasEnded():
                st.RollBack()

    loc = old.Location
    if not isinstance(loc, DB.LocationPoint):
        raise Exception(u"Kein Punkt-Element (linienbasiert) – nicht unterstützt")
    p = loc.Point
    hand = old.HandOrientation
    old_tr = old.GetTransform()
    host = old.Host
    new = None
    method = None

    # 2) gleicher Host / gleiche Fläche
    if old.HostFace is not None:
        try:
            new = doc.Create.NewFamilyInstance(old.HostFace, p, hand, target)
            doc.Regenerate()
            off_old = old.get_Parameter(DB.BuiltInParameter.INSTANCE_FREE_HOST_OFFSET_PARAM)
            off_new = new.get_Parameter(DB.BuiltInParameter.INSTANCE_FREE_HOST_OFFSET_PARAM)
            if off_old and off_new and not off_new.IsReadOnly:
                off_new.Set(off_old.AsDouble())
            doc.Regenerate()
            orient_like(new, old_tr, new.Location.Point)
            check(new, p, old_tr)
            method = u"gleiche Fläche"
        except Exception:
            if new is not None and new.IsValidObject:
                doc.Delete(new.Id)
            new = None
    if new is None and host is not None and not isinstance(host, (DB.Level, DB.RevitLinkInstance)):
        try:
            new = doc.Create.NewFamilyInstance(p, target, host, get_level(old),
                                               DB.Structure.StructuralType.NonStructural)
            doc.Regenerate()
            orient_like(new, old_tr, p)
            check(new, p, old_tr)
            method = u"gleicher Host"
        except Exception:
            if new is not None and new.IsValidObject:
                doc.Delete(new.Id)
            new = None

    # 3) Rückfall: an Ebene mit gleicher Höhe und Drehung
    if new is None:
        level = get_level(old)
        base = DB.XYZ(p.X, p.Y, level.Elevation)
        new = doc.Create.NewFamilyInstance(base, target, level,
                                           DB.Structure.StructuralType.NonStructural)
        doc.Regenerate()
        set_height(new, level, p.Z)
        doc.Regenerate()
        orient_like(new, old_tr, new.Location.Point)
        check(new, p, old_tr)
        method = u"an Ebene {}".format(level.Name) + (u" (Host nicht verfügbar)" if host is not None and not isinstance(host, DB.Level) else u"")

    copy_basic_params(old, new)
    doc.Delete(old.Id)
    return method, new.Id


def align_origins(new, world_src, p_tgt, align_z):
    """Neues Exemplar so verschieben, dass sein Ursprung p_tgt (Familienkoordinaten) auf dem
    Ursprung des alten Exemplars (world_src) liegt. Gibt True zurück, wenn verschoben wurde."""
    # „Höhe“ heißt hier: entlang der eigenen z-Achse des Bauteils. Bei einem gekippten Bauteil
    # (z. B. T-Stück flach in der Wand) zeigt die nicht nach oben, sondern aus der Wand heraus.
    up = new.GetTransform().BasisZ
    w_tgt = new.GetTransform().OfPoint(p_tgt)
    mv = world_src - w_tgt
    if not align_z:
        mv = mv - up * mv.DotProduct(up)
    moved = False
    if mv.GetLength() * MM > 0.01:
        DB.ElementTransformUtils.MoveElement(doc, new.Id, mv)
        doc.Regenerate()
        moved = True
    d = new.GetTransform().OfPoint(p_tgt) - world_src
    dz = abs(d.DotProduct(up)) * MM
    dxy = (d - up * d.DotProduct(up)).GetLength() * MM
    if not align_z:
        dz = 0.0
    if dxy > TOL_POS_MM or dz > TOL_POS_MM:
        raise Exception(u"Ursprünge liegen nicht aufeinander (Abweichung {:.1f} mm), "
                        u"z. B. gesperrt oder durch den Host eingeschränkt".format(max(dxy, dz)))
    return moved


def collect_placed(view_id=None):
    """Platzierte Exemplare je Typ (ohne verschachtelte Familien und ohne projektinterne Familien)."""
    col = DB.FilteredElementCollector(doc, view_id) if view_id else DB.FilteredElementCollector(doc)
    found = defaultdict(list)
    for inst in col.OfClass(DB.FamilyInstance):
        if inst.SuperComponent is not None:      # verschachtelte Familien nicht anfassen
            continue
        sym = inst.Symbol
        if sym is None or sym.Family.IsInPlace:
            continue
        found[sym.Id].append(inst)
    return found


# ---------------------------------------------------------------- 1. Bereich wählen
VIEW_LABEL = u"Aktive Ansicht „{}“".format(view.Name)
PROJECT_LABEL = u"Ganzes Projekt"
scope_choices = [PROJECT_LABEL] if view.IsTemplate else [VIEW_LABEL, PROJECT_LABEL]
scope_key = ui.command_switch(scope_choices, message=u"Wo soll ersetzt werden?")
if not scope_key:
    script.exit()
scope_view = scope_key == VIEW_LABEL
scope_text = u"Ansicht „{}“".format(view.Name) if scope_view else u"gesamtes Projekt"

placed_project = collect_placed()
if scope_view:
    try:
        placed_scope = collect_placed(view.Id)
    except Exception:
        ui.alert(u"Diese Ansicht lässt sich nicht durchsuchen. Grundriss, Schnitt oder 3D öffnen "
                    u"oder „{}“ wählen.".format(PROJECT_LABEL), exitscript=True)
else:
    placed_scope = placed_project

if not placed_scope:
    ui.alert(u"Keine Bauteile gefunden ({}).".format(scope_text), exitscript=True)
if len(placed_project) < 2:
    ui.alert(u"Kein anderer Typ im Projekt platziert.", exitscript=True)

# ---------------------------------------------------------------- 2. Typen und Ursprünge wählen
picked = pick_types(u"Bereich: {}".format(scope_text), build_entries(placed_scope),
                    u"Im Projekt platzierte Typen",
                    build_entries(placed_project, count_suffix=u"× im Projekt"), placed_project)
if picked is None:
    script.exit()
src_id, tgt_id, p_src, p_tgt, align_z, o_src, o_tgt, rot, rot_text = picked
src_sym = doc.GetElement(src_id)
tgt_sym = doc.GetElement(tgt_id)
olds = placed_scope[src_sym.Id]

# ---------------------------------------------------------------- 3. Sicherheitsabfrage
src_name = u"{} : {}".format(src_sym.Family.Name, type_name(src_sym))
tgt_name = u"{} : {}".format(tgt_sym.Family.Name, type_name(tgt_sym))
hint = u""
if src_sym.Category and tgt_sym.Category and src_sym.Category.Id != tgt_sym.Category.Id:
    hint = (u"\n\nAndere Kategorie ({} → {}): Bauteile werden neu gesetzt, Beschriftungen und "
            u"Stromkreise gehen verloren.").format(src_sym.Category.Name, tgt_sym.Category.Name)
origin_text = u"\n\nUrsprung bisher: {}\nUrsprung neu: {}".format(snap_text(o_src), snap_text(o_tgt))
if not rot.IsIdentity:
    origin_text += u"\nDrehung: {}".format(rot_text)

ok = ui.alert(
    u"{} × ersetzen ({})?\n\n{}\n→ {}{}{}\n\nUngültig gewordene Bemaßungen werden gelöscht "
    u"und im Bericht gelistet."
    .format(len(olds), scope_text, src_name, tgt_name, origin_text, hint),
    title=u"Familie ersetzen", yes=True, no=True)
if not ok:
    script.exit()

# ---------------------------------------------------------------- 4. Ersetzen
done, failed = [], []
n_moved = 0
t = DB.Transaction(doc, u"Familie ersetzen: {} → {}".format(src_name, tgt_name))
swallower = WarningSwallower()
opts = t.GetFailureHandlingOptions()
opts.SetFailuresPreprocessor(swallower)
opts.SetClearAfterRollback(True)
t.SetFailureHandlingOptions(opts)
t.Start()
try:
    if not tgt_sym.IsActive:
        tgt_sym.Activate()
        doc.Regenerate()
    for old in olds:
        old_id = old.Id
        old_tr = old.GetTransform()
        world_src = old_tr.OfPoint(p_src)                 # Ursprung des alten Exemplars
        st = DB.SubTransaction(doc)
        st.Start()
        try:
            method, new_id = replace_one(old, tgt_sym)
            if not rot.IsIdentity:
                apply_rotation(doc.GetElement(new_id), old_tr, rot, p_tgt)
            if align_origins(doc.GetElement(new_id), world_src, p_tgt, align_z):
                n_moved += 1
            st.Commit()
            done.append((old_id, new_id, method))
        except Exception as ex:
            st.RollBack()
            failed.append((old_id, unicode(ex)))
    status = t.Commit()
    if status != DB.TransactionStatus.Committed:
        msg = u"\n".join(sorted(set(swallower.errors))[:5]) or unicode(status)
        ui.alert(u"Revit hat den Vorgang verworfen – es wurde nichts geändert.\n\n{}".format(msg),
                    title=u"Familie ersetzen", exitscript=True)
except Exception as ex:
    t.RollBack()
    ui.alert(u"Abgebrochen, es wurde nichts geändert:\n{}".format(ex), exitscript=True)

# ---------------------------------------------------------------- 5. Bericht
output.print_md(u"## Familie ersetzen")
output.print_md(u"**{}** → **{}** ({})".format(src_name, tgt_name, scope_text))
output.print_md(u"Ursprung bisher: {}  \nUrsprung neu: {}  \nHöhe angeglichen: {} · Drehung: {}".format(
    snap_text(o_src), snap_text(o_tgt), u"ja" if align_z else u"nein", rot_text))
output.print_md(u"Ersetzt: **{}** (davon {} verschoben) · Nicht ersetzt: **{}**".format(
    len(done), n_moved, len(failed)))
by_method = defaultdict(int)
for _, _, m in done:
    by_method[m] += 1
for m, n in sorted(by_method.items()):
    output.print_md(u"- {}: {}".format(m, n))
if swallower.deleted_dims:
    output.print_md(u"### Gelöschte Bemaßungen ({})".format(
        len(swallower.deleted_dims)))
    per_view = defaultdict(list)
    for dim_id, vname in swallower.deleted_dims:
        per_view[vname].append(dim_id)
    for vname, ids in sorted(per_view.items()):
        output.print_md(u"- **{}**: {} Stück (Ids {})".format(vname, len(ids), u", ".join(str(i) for i in ids)))
    ui.alert(u"{} ungültige Bemaßungen gelöscht, siehe Bericht.".format(len(swallower.deleted_dims)),
                title=u"Familie ersetzen")
if failed:
    output.print_md(u"### Nicht ersetzt (unverändert)")
    for eid, msg in failed:
        print(u"{}  {}".format(output.linkify(eid), msg))
