# -*- coding: utf-8 -*-
"""Maßstab von Legenden des Knopfs „Legende erstellen“ (tp_Legende …).

In einer Legende sind Bilder und Linien in Modellgröße gespeichert: Bei einem größeren Maßstab
werden sie auf dem Plan kleiner. Texte haben dagegen eine feste Papiergröße und würden sich mit den
kleineren Bildern überlappen. Deshalb bekommt jeder Text beim Maßstabswechsel einen Texttyp mit
passend verkleinerter (bzw. vergrößerter) Schrift, z. B. bei 1:100 statt 1:50 halb so groß.
So wird die ganze Legende einheitlich kleiner oder größer, wie eine normale Ansicht.

Die Texttypen heißen „<Basistyp> (tp_Legende 1-<Maßstab>)“ und werden bei Bedarf angelegt.

Ausgelöst wird das über den Knopf „Legende erstellen“, gestartet in der Legende (kein
Hintergrund-Updater: der hat Revit beim pyRevit-Reload zum Absturz gebracht)."""
import System
from Autodesk.Revit import DB
from Autodesk.Revit.DB.ExtensibleStorage import SchemaBuilder, Schema, Entity, AccessLevel

FT = 304.8
CELL_MM = 16.0                 # Bildfeld auf dem Plan beim Erstellen, wie im Knopf
LEGEND_PREFIX = u"tp_Legende "
TYPE_TAG = u" (tp_Legende 1-"     # Doppelpunkt ist in Typnamen nicht erlaubt
SCALE_SCHEMA_GUID = System.Guid("6f1d2c3a-4b5e-4f70-9a81-2c3d4e5f6a71")
SCALE_FIELD = "Massstab"


def is_tp_legend(v):
    return (isinstance(v, DB.View) and v.ViewType == DB.ViewType.Legend and not v.IsTemplate
            and v.Name.startswith(LEGEND_PREFIX))


def _name(e):
    return DB.Element.Name.GetValue(e)


# ---------------------------------------------------------------- Aufbau-Maßstab merken
def scale_schema():
    s = Schema.Lookup(SCALE_SCHEMA_GUID)
    if s is None:
        sb = SchemaBuilder(SCALE_SCHEMA_GUID)
        sb.SetSchemaName("tpLegendeMassstab")
        sb.SetReadAccessLevel(AccessLevel.Public)
        sb.SetWriteAccessLevel(AccessLevel.Public)
        sb.AddSimpleField(SCALE_FIELD, System.Int32)
        s = sb.Finish()
    return s


def store_scale(v, sc):
    """Maßstab, für den die Legende aufgebaut ist (Texte in Originalgröße), an der Legende speichern."""
    ent = Entity(scale_schema())
    ent.Set[System.Int32](SCALE_FIELD, System.Int32(sc))
    v.SetEntity(ent)


def built_scale(v):
    """Maßstab, für den die Legende aufgebaut ist. Ältere Legenden ohne gespeicherten Wert:
    aus der Bildgröße zurückrechnen (Bilder waren beim Erstellen CELL_MM auf dem Plan groß)."""
    try:
        s = Schema.Lookup(SCALE_SCHEMA_GUID)
        if s is not None:
            ent = v.GetEntity(s)
            if ent is not None and ent.IsValid():
                val = ent.Get[System.Int32](SCALE_FIELD)
                if val > 0:
                    return int(val)
    except Exception:
        pass
    sizes = sorted(max(i.Width, i.Height) for i in
                   DB.FilteredElementCollector(v.Document, v.Id).OfClass(DB.ImageInstance))
    if sizes:
        return int(round(sizes[len(sizes) // 2] * FT / CELL_MM))
    return None


# ---------------------------------------------------------------- Texttypen
def _text_types(doc):
    return dict((_name(t), t) for t in DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType))


def base_type(doc, tt, types):
    """Ursprünglicher Texttyp (ohne Zusatz „(tp_Legende 1:…)“)."""
    n = _name(tt)
    if TYPE_TAG in n:
        return types.get(n.split(TYPE_TAG)[0], tt)
    return tt


def type_for_scale(doc, base, built, sc, types):
    """Texttyp, dessen Schrift bei 1:sc so groß wirkt wie der Basistyp bei 1:built."""
    if sc == built:
        return base
    name = u"{}{}{})".format(_name(base), TYPE_TAG, sc)
    t = types.get(name)
    if t is None:
        t = base.Duplicate(name)
        types[name] = t
    f = float(built) / sc
    for bip in (DB.BuiltInParameter.TEXT_SIZE, DB.BuiltInParameter.TEXT_TAB_SIZE):
        bp = base.get_Parameter(bip)
        p = t.get_Parameter(bip)
        if bp is not None and p is not None and not p.IsReadOnly:
            want = bp.AsDouble() * f
            if abs(p.AsDouble() - want) > 1e-9:
                p.Set(want)
    return t


def adapt(v):
    """Texte der Legende an den aktuellen Maßstab anpassen (in einer offenen Transaktion).
    Gibt (Aufbau-Maßstab, Maßstab, geänderte Texte) zurück oder None ohne Bilder des Knopfs."""
    doc = v.Document
    built = built_scale(v)
    if built is None:
        return None
    if Schema.Lookup(SCALE_SCHEMA_GUID) is None or not v.GetEntity(Schema.Lookup(SCALE_SCHEMA_GUID)).IsValid():
        store_scale(v, built)          # ältere Legende: Aufbau-Maßstab festhalten
    sc = v.Scale
    types = _text_types(doc)
    changed = 0
    for note in DB.FilteredElementCollector(doc, v.Id).OfClass(DB.TextNote):
        cur = doc.GetElement(note.GetTypeId())
        want = type_for_scale(doc, base_type(doc, cur, types), built, sc, types)
        if want.Id != cur.Id:
            note.ChangeTypeId(want.Id)
            changed += 1
    return built, sc, changed


def needs_adapt(v):
    """True, wenn die Schrift nicht zum eingestellten Maßstab passt (z. B. Maßstab von Hand geändert)."""
    doc = v.Document
    built = built_scale(v)
    if built is None:
        return False
    types = _text_types(doc)
    for note in DB.FilteredElementCollector(doc, v.Id).OfClass(DB.TextNote):
        cur = doc.GetElement(note.GetTypeId())
        base = base_type(doc, cur, types)
        want = _name(base) if v.Scale == built else u"{}{}{})".format(_name(base), TYPE_TAG, v.Scale)
        if _name(cur) != want:
            return True
    return False
