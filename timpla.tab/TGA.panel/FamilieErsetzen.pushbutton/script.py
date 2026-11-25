# -*- coding: utf-8 -*-
"""Ersetzt alle Exemplare eines Familientyps (in der aktiven Ansicht oder im ganzen Projekt)
durch einen anderen Familientyp. Angeboten werden nur Typen, die im Projekt platziert sind."""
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
                            HorizontalAlignment)
from System.Windows.Controls import (DockPanel, Dock, TextBox, TextBlock, ListBox, ListBoxItem,
                                     Button, Border, StackPanel, Orientation, CheckBox)
from System.Windows.Input import Cursors
from System.Windows.Media import SolidColorBrush, Color

from pyrevit import revit, DB, forms, script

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


GEWERK_GUID = System.Guid("bb166471-0a57-4a01-9e82-f884d2bf2523")   # tp-TGA_Gewerk (Typparameter)
GEWERK_ORDER = [u"SAN", u"HZG", u"RLT", u"ELT"]
GEWERK_TITLES = {u"SAN": u"SAN – Sanitär", u"HZG": u"HZG – Heizung",
                 u"RLT": u"RLT – Lüftung", u"ELT": u"ELT – Elektro"}
NO_GEWERK = u"–"


# ---------------------------------------------------------------- Hilfsfunktionen
def gewerk(sym):
    """Gewerk aus tp-TGA_Gewerk, sonst aus dem Typnamen (tp_TGA_<Gewerk>_...), sonst '–'."""
    p = sym.get_Parameter(GEWERK_GUID)
    if p is not None and p.AsString():
        return p.AsString().strip().upper()
    parts = type_name(sym).split(u"_")
    if len(parts) > 2 and parts[0] == u"tp" and parts[1] == u"TGA":
        return parts[2].upper()
    return NO_GEWERK


def group_title(sym):
    g = gewerk(sym)
    if g == NO_GEWERK:
        return u"Sonstige"
    return GEWERK_TITLES.get(g, g)


def sort_key(sym):
    """Sortierung: SAN, HZG, RLT, ELT, weitere Gewerke, Sonstige; darin nach Typname."""
    g = gewerk(sym)
    rank = GEWERK_ORDER.index(g) if g in GEWERK_ORDER else (len(GEWERK_ORDER) + (1 if g == NO_GEWERK else 0))
    return (rank, g, type_name(sym).lower(), sym.Family.Name.lower())


def short_name(name):
    """Typname ab Position 4 (Bauteil_Hersteller_Medium), wenn er mit tp_TGA_ beginnt."""
    parts = name.split(u"_")
    if len(parts) > 3 and parts[0] == u"tp" and parts[1] == u"TGA":
        return u"_".join(parts[3:])
    return name


def build_entries(placed, skip_id=None, count_suffix=u"×"):
    """Liste (Überschrift, voller Text, Kurztext, TypId), sortiert. Angezeigt wird nur der
    Typname; der Familienname kommt nur dazu, wenn derselbe Typname mehrfach vorkommt."""
    syms = [doc.GetElement(sid) for sid in placed if sid != skip_id]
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


def pick_type(title, entries):
    """Auswahlfenster mit Suchfeld und grau hinterlegten, auf- und zuklappbaren
    Gewerk-Überschriften. Gibt die gewählte TypId zurück oder None (abgebrochen)."""
    win = Window()
    win.Title = title
    win.Width = 800
    win.Height = 650
    win.WindowStartupLocation = WindowStartupLocation.CenterScreen

    root = DockPanel()
    root.Margin = Thickness(10)

    search_label = TextBlock()
    search_label.Text = u"Suchen (durchsucht immer den vollständigen Typnamen):"
    search_label.Margin = Thickness(0, 0, 0, 3)
    DockPanel.SetDock(search_label, Dock.Top)
    search = TextBox()
    search.Margin = Thickness(0, 0, 0, 6)
    search.Padding = Thickness(3)
    DockPanel.SetDock(search, Dock.Top)

    tools = DockPanel()
    tools.Margin = Thickness(0, 0, 0, 6)
    DockPanel.SetDock(tools, Dock.Top)
    full_cb = CheckBox()
    full_cb.Content = u"Vollständige Typnamen anzeigen"
    full_cb.IsChecked = bool(cfg.get_option("show_full_names", False))
    full_cb.VerticalAlignment = System.Windows.VerticalAlignment.Center
    expand_btn = Button()
    expand_btn.Content = u"Alle aufklappen"
    expand_btn.Padding = Thickness(8, 2, 8, 2)
    expand_btn.Margin = Thickness(8, 0, 0, 0)
    collapse_btn = Button()
    collapse_btn.Content = u"Alle zuklappen"
    collapse_btn.Padding = Thickness(8, 2, 8, 2)
    collapse_btn.Margin = Thickness(8, 0, 0, 0)
    DockPanel.SetDock(collapse_btn, Dock.Right)
    DockPanel.SetDock(expand_btn, Dock.Right)
    tools.Children.Add(collapse_btn)
    tools.Children.Add(expand_btn)
    tools.Children.Add(full_cb)

    buttons = StackPanel()
    buttons.Orientation = Orientation.Horizontal
    buttons.HorizontalAlignment = HorizontalAlignment.Right
    buttons.Margin = Thickness(0, 8, 0, 0)
    DockPanel.SetDock(buttons, Dock.Bottom)
    cancel_btn = Button()
    cancel_btn.Content = u"Abbrechen"
    cancel_btn.Width = 100
    cancel_btn.Height = 28
    cancel_btn.Margin = Thickness(0, 0, 8, 0)
    cancel_btn.IsCancel = True
    ok_btn = Button()
    ok_btn.Content = u"Weiter"
    ok_btn.Width = 100
    ok_btn.Height = 28
    ok_btn.IsDefault = True
    ok_btn.IsEnabled = False
    buttons.Children.Add(cancel_btn)
    buttons.Children.Add(ok_btn)

    lb = ListBox()
    root.Children.Add(search_label)
    root.Children.Add(search)
    root.Children.Add(tools)
    root.Children.Add(buttons)
    root.Children.Add(lb)
    win.Content = root

    header_brush = SolidColorBrush(Color.FromRgb(0xE8, 0xE8, 0xE8))
    groups = []
    for group, _, _, _ in entries:
        if group not in groups:
            groups.append(group)
    collapsed = set()          # zugeklappte Gewerke (am Anfang alle offen)
    result = [None]
    state = {"selected": None}

    def toggle(group):
        if group in collapsed:
            collapsed.discard(group)
        else:
            collapsed.add(group)
        fill()

    def make_header(group, count, first):
        arrow = u"▶" if group in collapsed else u"▼"      # ▶ zu / ▼ offen
        box = Border()
        box.Background = header_brush
        box.Padding = Thickness(6, 3, 6, 3)
        box.Cursor = Cursors.Hand
        caption = TextBlock()
        caption.Text = u"{}  {}   ({})".format(arrow, group, count)
        caption.FontWeight = FontWeights.Bold
        box.Child = caption
        box.ToolTip = u"Klicken zum Auf- oder Zuklappen"
        box.MouseLeftButtonDown += lambda s, e: (toggle(group), setattr(e, "Handled", True))
        header = ListBoxItem()
        header.Content = box
        header.HorizontalContentAlignment = HorizontalAlignment.Stretch
        header.Focusable = False
        header.Margin = Thickness(0, 0 if first else 8, 0, 2)
        return header

    def fill(*args):
        query = (search.Text or u"").strip().lower()
        show_full = bool(full_cb.IsChecked)
        lb.Items.Clear()
        visible = {}
        for group, full, short, value in entries:
            if query and query not in full.lower() and query not in group.lower():
                continue
            visible.setdefault(group, []).append((full if show_full else short, full, value))
        first = True
        for group in groups:
            if group not in visible:
                continue
            lb.Items.Add(make_header(group, len(visible[group]), first))
            first = False
            if group in collapsed and not query:      # beim Suchen immer alles zeigen
                continue
            for text, full, value in visible[group]:
                item = ListBoxItem()
                item.Content = text
                item.ToolTip = full
                item.Tag = value
                item.Padding = Thickness(16, 1, 4, 1)
                lb.Items.Add(item)
                if value == state["selected"]:
                    item.IsSelected = True
        selection_changed()

    def selection_changed(*args):
        item = lb.SelectedItem
        if item is not None and item.Tag is not None:
            state["selected"] = item.Tag
            ok_btn.IsEnabled = True
        else:
            ok_btn.IsEnabled = False

    def accept(*args):
        item = lb.SelectedItem
        if item is not None and item.Tag is not None:
            result[0] = item.Tag
            win.Close()

    def accept_double_click(sender, args):
        # nur, wenn wirklich auf einen Typ doppelgeklickt wurde (nicht auf eine Überschrift)
        item = lb.SelectedItem
        if item is not None and item.Tag is not None and item.IsMouseOver:
            accept()

    def set_all(close):
        collapsed.clear()
        if close:
            collapsed.update(groups)
        fill()

    def full_changed(*args):
        cfg.show_full_names = bool(full_cb.IsChecked)
        script.save_config()
        fill()

    search.TextChanged += fill
    full_cb.Checked += full_changed
    full_cb.Unchecked += full_changed
    expand_btn.Click += lambda s, e: set_all(False)
    collapse_btn.Click += lambda s, e: set_all(True)
    lb.SelectionChanged += selection_changed
    lb.MouseDoubleClick += accept_double_click
    ok_btn.Click += accept
    win.Loaded += lambda s, e: search.Focus()
    fill()
    win.ShowDialog()
    return result[0]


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


def rotate_to(inst, point, hand_target):
    h = inst.HandOrientation
    ang = math.atan2(hand_target.Y, hand_target.X) - math.atan2(h.Y, h.X)
    if abs(ang) > 1e-9:
        axis = DB.Line.CreateBound(point, point + DB.XYZ.BasisZ)
        DB.ElementTransformUtils.RotateElement(doc, inst.Id, axis, ang)


def copy_basic_params(src, dst):
    for bip in (DB.BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS,
                DB.BuiltInParameter.ALL_MODEL_MARK):
        ps, pd = src.get_Parameter(bip), dst.get_Parameter(bip)
        if ps and pd and ps.HasValue and not pd.IsReadOnly:
            try:
                pd.Set(ps.AsString() or u"")
            except Exception:
                pass


def check(new, p_old, hand_old):
    q = new.Location.Point
    dev = q.DistanceTo(p_old) * MM
    dot = max(-1.0, min(1.0, new.HandOrientation.DotProduct(hand_old)))
    rot = math.degrees(math.acos(dot))
    if dev > TOL_POS_MM or rot > TOL_ROT_DEG:
        raise Exception(u"Abweichung {:.1f} mm / {:.1f}°".format(dev, rot))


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
            check(new, p, hand)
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
            rotate_to(new, p, hand)
            doc.Regenerate()
            check(new, p, hand)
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
        rotate_to(new, new.Location.Point, hand)
        doc.Regenerate()
        check(new, p, hand)
        method = u"an Ebene {}".format(level.Name) + (u" (Host nicht verfügbar)" if host is not None and not isinstance(host, DB.Level) else u"")

    copy_basic_params(old, new)
    doc.Delete(old.Id)
    return method, new.Id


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
VIEW_LABEL = u"Nur in der aktiven Ansicht „{}“".format(view.Name)
PROJECT_LABEL = u"Im gesamten Projekt"
scope_choices = [PROJECT_LABEL] if view.IsTemplate else [VIEW_LABEL, PROJECT_LABEL]
scope_key = forms.CommandSwitchWindow.show(scope_choices, message=u"1/3 – Wo soll ersetzt werden?")
if not scope_key:
    script.exit()
scope_view = scope_key == VIEW_LABEL
scope_text = u"Ansicht „{}“".format(view.Name) if scope_view else u"gesamtes Projekt"

placed_project = collect_placed()
if scope_view:
    try:
        placed_scope = collect_placed(view.Id)
    except Exception:
        forms.alert(u"Die aktive Ansicht „{}“ kann nicht nach Bauteilen durchsucht werden. "
                    u"Bitte eine Grundriss-, Schnitt- oder 3D-Ansicht öffnen oder „{}“ wählen."
                    .format(view.Name, PROJECT_LABEL), exitscript=True)
else:
    placed_scope = placed_project

if not placed_scope:
    forms.alert(u"Im Bereich „{}“ wurden keine platzierten Familienexemplare gefunden.".format(scope_text),
                exitscript=True)

# ---------------------------------------------------------------- 2. Quelltyp wählen
src_id = pick_type(u"2/3 – Welcher Typ soll ersetzt werden? ({})".format(scope_text),
                   build_entries(placed_scope))
if src_id is None:
    script.exit()
src_sym = doc.GetElement(src_id)
olds = placed_scope[src_sym.Id]

# ---------------------------------------------------------------- 3. Zieltyp wählen (nur im Projekt platzierte Typen)
tgt_entries = build_entries(placed_project, skip_id=src_sym.Id, count_suffix=u"× im Projekt")
if not tgt_entries:
    forms.alert(u"Im Projekt ist kein anderer Familientyp platziert, durch den ersetzt werden könnte.",
                exitscript=True)

tgt_id = pick_type(u"3/3 – Durch welchen Typ soll ersetzt werden? (im Projekt platzierte Typen)",
                   tgt_entries)
if tgt_id is None:
    script.exit()
tgt_sym = doc.GetElement(tgt_id)

# ---------------------------------------------------------------- 3. Sicherheitsabfrage
src_name = u"{} : {}".format(src_sym.Family.Name, type_name(src_sym))
tgt_name = u"{} : {}".format(tgt_sym.Family.Name, type_name(tgt_sym))
hint = u""
if src_sym.Category and tgt_sym.Category and src_sym.Category.Id != tgt_sym.Category.Id:
    hint = (u"\n\nHinweis: unterschiedliche Kategorien ({} → {}). Die Exemplare werden "
            u"neu gesetzt, Beschriftungen und Stromkreise gehen dabei verloren."
            ).format(src_sym.Category.Name, tgt_sym.Category.Name)

ok = forms.alert(
    u"Möchtest du wirklich\n\n   {}\n\ndurch\n\n   {}\n\nersetzen?\n\n"
    u"Dabei werden {} Exemplare (Bereich: {}) gelöscht und durch die neue Familie ersetzt.{}"
    u"\n\nAchtung: Bemaßungen (auch in anderen Ansichten), die sich auf diese Exemplare beziehen "
    u"und dadurch ungültig werden, werden gelöscht und im Bericht aufgelistet."
    .format(src_name, tgt_name, len(olds), scope_text, hint),
    title=u"Familie ersetzen", yes=True, no=True)
if not ok:
    script.exit()

# ---------------------------------------------------------------- 4. Ersetzen
done, failed = [], []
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
        st = DB.SubTransaction(doc)
        st.Start()
        try:
            method, new_id = replace_one(old, tgt_sym)
            st.Commit()
            done.append((old_id, new_id, method))
        except Exception as ex:
            st.RollBack()
            failed.append((old_id, unicode(ex)))
    status = t.Commit()
    if status != DB.TransactionStatus.Committed:
        msg = u"\n".join(sorted(set(swallower.errors))[:5]) or unicode(status)
        forms.alert(u"Revit hat den Vorgang verworfen – es wurde nichts geändert.\n\n{}".format(msg),
                    title=u"Familie ersetzen", exitscript=True)
except Exception as ex:
    t.RollBack()
    forms.alert(u"Abgebrochen, es wurde nichts geändert:\n{}".format(ex), exitscript=True)

# ---------------------------------------------------------------- 5. Bericht
output.print_md(u"## Familie ersetzen")
output.print_md(u"**{}** → **{}** – Bereich: *{}*".format(src_name, tgt_name, scope_text))
output.print_md(u"Ersetzt: **{}** | Fehlgeschlagen: **{}**".format(len(done), len(failed)))
by_method = defaultdict(int)
for _, _, m in done:
    by_method[m] += 1
for m, n in sorted(by_method.items()):
    output.print_md(u"- {}: {}".format(m, n))
if swallower.deleted_dims:
    output.print_md(u"### Gelöschte Bemaßungen ({}) – Referenzen waren ungültig geworden".format(
        len(swallower.deleted_dims)))
    per_view = defaultdict(list)
    for dim_id, vname in swallower.deleted_dims:
        per_view[vname].append(dim_id)
    for vname, ids in sorted(per_view.items()):
        output.print_md(u"- **{}**: {} Stück (Ids {})".format(vname, len(ids), u", ".join(str(i) for i in ids)))
    forms.alert(u"Es wurden {} Bemaßungen gelöscht, deren Referenzen ungültig geworden sind.\n"
                u"Details stehen im Bericht.".format(len(swallower.deleted_dims)),
                title=u"Familie ersetzen – Hinweis")
if failed:
    output.print_md(u"### Nicht ersetzt (unverändert geblieben)")
    for eid, msg in failed:
        print(u"{}  {}".format(output.linkify(eid), msg))
