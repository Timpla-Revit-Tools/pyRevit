# -*- coding: utf-8 -*-
"""Ersetzt alle Exemplare eines Familientyps in der aktiven Ansicht durch einen anderen Familientyp."""
__title__ = u"Familie\nersetzen"
__author__ = u"timpla"

import math
from collections import defaultdict

from pyrevit import revit, DB, forms, script

try:            # IronPython 2
    unicode
except NameError:  # IronPython 3 / CPython
    unicode = str

doc = revit.doc
uidoc = revit.uidoc
view = doc.ActiveView
output = script.get_output()

MM = 304.8
TOL_POS_MM = 1.0      # erlaubte Lageabweichung
TOL_ROT_DEG = 0.5     # erlaubte Drehabweichung


# ---------------------------------------------------------------- Hilfsfunktionen
def type_label(sym):
    cat = sym.Category.Name if sym.Category else u"?"
    return u"{} | {} : {}".format(cat, sym.Family.Name, type_name(sym))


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
    if getattr(view, "GenLevel", None):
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


# ---------------------------------------------------------------- 1. Quelltyp wählen
if view.IsTemplate:
    forms.alert(u"Die aktive Ansicht ist eine Ansichtsvorlage.", exitscript=True)

in_view = defaultdict(list)
for inst in DB.FilteredElementCollector(doc, view.Id).OfClass(DB.FamilyInstance):
    if inst.SuperComponent is not None:      # verschachtelte Familien nicht anfassen
        continue
    in_view[inst.Symbol.Id].append(inst)

if not in_view:
    forms.alert(u"In der aktiven Ansicht wurden keine Familienexemplare gefunden.", exitscript=True)

src_options = {}
for sid, insts in in_view.items():
    sym = doc.GetElement(sid)
    src_options[u"{}   ({}×)".format(type_label(sym), len(insts))] = sid

src_key = forms.SelectFromList.show(sorted(src_options.keys()),
                                    title=u"1/2 – Welche Familie soll ersetzt werden? (aktive Ansicht)",
                                    button_name=u"Weiter", multiselect=False, width=800, height=600)
if not src_key:
    script.exit()
src_sym = doc.GetElement(src_options[src_key])
olds = in_view[src_sym.Id]

# ---------------------------------------------------------------- 2. Zieltyp wählen
tgt_options = {}
for sym in DB.FilteredElementCollector(doc).OfClass(DB.FamilySymbol):
    if sym.Id == src_sym.Id or sym.Family.IsInPlace:
        continue
    tgt_options[type_label(sym)] = sym.Id

tgt_key = forms.SelectFromList.show(sorted(tgt_options.keys()),
                                    title=u"2/2 – Durch welche Familie soll ersetzt werden?",
                                    button_name=u"Weiter", multiselect=False, width=800, height=600)
if not tgt_key:
    script.exit()
tgt_sym = doc.GetElement(tgt_options[tgt_key])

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
    u"Dabei werden {} Exemplare in der Ansicht „{}“ gelöscht und durch die neue Familie ersetzt.{}"
    u"\n\nAchtung: Bemaßungen (auch in anderen Ansichten), die sich auf diese Exemplare beziehen "
    u"und dadurch ungültig werden, werden gelöscht und im Bericht aufgelistet."
    .format(src_name, tgt_name, len(olds), view.Name, hint),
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
output.print_md(u"**{}** → **{}** in Ansicht *{}*".format(src_name, tgt_name, view.Name))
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
