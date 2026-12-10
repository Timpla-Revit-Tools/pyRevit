# -*- coding: utf-8 -*-
"""Einheitliches Aussehen aller TimplaTools-Fenster: Firmenfarben, Logo, kleine Signatur mit
Versionsnummer und einfache Dialoge (Hinweis, Ja/Nein, Auswahl, Liste, Texteingabe).

Nutzung im Knopf:
    ui = Tool(u"PDF-Export", u"1.0")
    ui.alert(u"Text")                      # wie forms.alert (yes/no/exitscript)
    ui.command_switch([...], message=...)  # wie forms.CommandSwitchWindow.show
    ui.select_from_list([...], title=...)  # wie forms.SelectFromList.show
    ui.ask_for_string(default, prompt)     # wie forms.ask_for_string
    win = ui.window(inhalt, breite, höhe)  # eigenes Fenster im Firmen-Rahmen
"""
import os
import clr
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")
clr.AddReference("WindowsBase")
import System
from System.Windows import (Window, Thickness, WindowStartupLocation, FontWeights, HorizontalAlignment,
                            VerticalAlignment, TextWrapping, CornerRadius, SizeToContent, ResizeMode)
from System.Windows.Controls import (DockPanel, Dock, TextBox, TextBlock, ListBox, ListBoxItem, Button,
                                     Border, StackPanel, Orientation, CheckBox, Image)
from System.Windows.Media import SolidColorBrush, Color, Brushes
from System.Windows.Media.Imaging import BitmapImage, BitmapCacheOption
from System.Windows.Interop import WindowInteropHelper

AUTHOR = u"Dunial"
LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tp_logo.png")


def brush(r, g, b, a=255):
    br = SolidColorBrush(Color.FromArgb(a, r, g, b))
    br.Freeze()
    return br


# Firmenfarben (timpla): dunkles Petrol, Neongrün, Weiß
DARK_RGB = (21, 46, 50)
GREEN_RGB = (98, 222, 58)
DARK = brush(*DARK_RGB)
GREEN = brush(*GREEN_RGB)
BG = brush(0xF3, 0xF5, 0xF4)          # Fenstergrund, leicht grünlich-grau
LINE = brush(0xD6, 0xDD, 0xDB)
MUTED = brush(0x5F, 0x6F, 0x70)
SOFT = brush(0xE8, 0xEE, 0xEC)        # Überschriften in Listen
HOVER = brush(0xE6, 0xF8, 0xDF)


def logo(height=20):
    """Firmenlogo (weiß, für dunklen Grund) oder None, falls die Datei fehlt."""
    if not os.path.exists(LOGO):
        return None
    bmp = BitmapImage()
    bmp.BeginInit()
    bmp.UriSource = System.Uri(LOGO)
    bmp.CacheOption = BitmapCacheOption.OnLoad        # Datei nicht sperren (Updates)
    bmp.EndInit()
    img = Image()
    img.Source = bmp
    img.Height = height
    return img


def text(value, size=None, bold=False, color=None, wrap=False):
    t = TextBlock()
    t.Text = value
    if size:
        t.FontSize = size
    if bold:
        t.FontWeight = FontWeights.SemiBold
    t.Foreground = color or DARK
    if wrap:
        t.TextWrapping = TextWrapping.Wrap
    t.VerticalAlignment = VerticalAlignment.Center
    return t


_BUTTON_XAML = u"""
<ControlTemplate xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
                 xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" TargetType="Button">
  <Border x:Name="b" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}"
          BorderThickness="1" CornerRadius="4" Padding="{TemplateBinding Padding}">
    <ContentPresenter HorizontalAlignment="{TemplateBinding HorizontalContentAlignment}"
                      VerticalAlignment="Center"/>
  </Border>
  <ControlTemplate.Triggers>
    <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="Opacity" Value="0.8"/></Trigger>
    <Trigger Property="IsPressed" Value="True"><Setter TargetName="b" Property="Opacity" Value="0.65"/></Trigger>
    <Trigger Property="IsEnabled" Value="False"><Setter TargetName="b" Property="Opacity" Value="0.4"/></Trigger>
  </ControlTemplate.Triggers>
</ControlTemplate>"""
_template = []


def _button_template():
    """Eigene Knopf-Vorlage: Farbe bleibt auch ausgegraut erhalten (Windows färbt sonst grau)."""
    if not _template:
        try:
            from System.Windows.Markup import XamlReader
            _template.append(XamlReader.Parse(_BUTTON_XAML))
        except Exception:
            _template.append(None)
    return _template[0]


def button(label, primary=False, tip=None, width=None):
    b = Button()
    tpl = _button_template()
    if tpl is not None:
        b.Template = tpl
    b.Content = label
    b.Padding = Thickness(12, 4, 12, 4)
    b.Margin = Thickness(6, 0, 0, 0)
    b.MinHeight = 28
    if width:
        b.Width = width
    if primary:
        b.Background = GREEN
        b.Foreground = DARK
        b.BorderBrush = GREEN
        b.FontWeight = FontWeights.SemiBold
    else:
        b.Background = Brushes.White
        b.Foreground = DARK
        b.BorderBrush = LINE
    if tip:
        b.ToolTip = tip
    return b


def small_button(label, tip=None):
    b = button(label, tip=tip)
    b.Padding = Thickness(8, 1, 8, 1)
    b.MinHeight = 0
    b.Margin = Thickness(4, 0, 0, 0)
    return b


def card(child, padding=10):
    c = Border()
    c.Background = Brushes.White
    c.BorderBrush = LINE
    c.BorderThickness = Thickness(1)
    c.CornerRadius = CornerRadius(6)
    c.Padding = Thickness(padding)
    c.Child = child
    return c


class Tool(object):
    """Fenster und Dialoge eines Knopfs im Firmen-Look. title: Name des Knopfs, version: z. B. u"1.0"."""

    def __init__(self, title, version):
        self.title = title
        self.version = version

    # ------------------------------------------------------------ Rahmen
    def window(self, content, width=None, height=None, title=None, resizable=True):
        win = Window()
        win.Title = title or self.title
        win.Background = BG
        win.WindowStartupLocation = WindowStartupLocation.CenterScreen
        if width and height:
            win.Width, win.Height = width, height
        else:
            win.SizeToContent = SizeToContent.WidthAndHeight
            win.ResizeMode = ResizeMode.NoResize
        if not resizable:
            win.ResizeMode = ResizeMode.NoResize
        try:        # vor Revit halten
            WindowInteropHelper(win).Owner = System.Diagnostics.Process.GetCurrentProcess().MainWindowHandle
        except Exception:
            pass

        root = DockPanel()
        head = Border()
        head.Background = DARK
        head.Padding = Thickness(16, 10, 16, 10)
        hp = DockPanel()
        lg = logo(18)
        if lg is not None:
            DockPanel.SetDock(lg, Dock.Right)
            lg.Margin = Thickness(16, 0, 0, 0)
            hp.Children.Add(lg)
        hp.Children.Add(text(title or self.title, 16, True, Brushes.White))
        head.Child = hp
        DockPanel.SetDock(head, Dock.Top)
        accent = Border()
        accent.Height = 3
        accent.Background = GREEN
        DockPanel.SetDock(accent, Dock.Top)

        sign = text(u"created by {} · v{}".format(AUTHOR, self.version), 9, color=DARK)
        sign.Opacity = 0.3
        sign.HorizontalAlignment = HorizontalAlignment.Right
        sign.Margin = Thickness(0, 0, 10, 4)
        DockPanel.SetDock(sign, Dock.Bottom)

        body = Border()
        body.Padding = Thickness(14, 12, 14, 4)
        body.Child = content
        root.Children.Add(head)
        root.Children.Add(accent)
        root.Children.Add(sign)
        root.Children.Add(body)
        win.Content = root
        return win

    def _dialog(self, message, content, buttons, width=460, title=None):
        """Kleiner Dialog: Text, optional Inhalt, Knopfzeile rechts. buttons: [(Text, Wert, primär)]."""
        result = [None]
        dp = DockPanel()
        dp.Width = width
        row = StackPanel()
        row.Orientation = Orientation.Horizontal
        row.HorizontalAlignment = HorizontalAlignment.Right
        row.Margin = Thickness(0, 14, 0, 6)
        DockPanel.SetDock(row, Dock.Bottom)
        dp.Children.Add(row)
        if message:
            msg = text(message, 13, wrap=True)
            msg.Margin = Thickness(0, 0, 0, 8 if content is not None else 0)
            DockPanel.SetDock(msg, Dock.Top)
            dp.Children.Add(msg)
        if content is not None:
            dp.Children.Add(content)
        win = self.window(dp, title=title)
        for label, value, primary in buttons:
            b = button(label, primary, width=96)
            if primary:
                b.IsDefault = True
            if value is None:
                b.IsCancel = True
            b.Click += (lambda v: (lambda s, e: (result.__setitem__(0, v), win.Close())))(value)
            row.Children.Add(b)
        return win, result

    # ------------------------------------------------------------ Dialoge
    def alert(self, message, title=None, yes=False, no=False, exitscript=False, **kwargs):
        if yes or no:
            btns = [(u"Ja", True, True), (u"Nein", None, False)]
        else:
            btns = [(u"OK", True, True)]
        win, result = self._dialog(message, None, btns, title=title)
        win.ShowDialog()
        ok = bool(result[0])
        if exitscript:
            from pyrevit import script
            script.exit()
        return ok

    def command_switch(self, options, message=None, title=None, **kwargs):
        """Auswahl per Knopf (eine Option je Zeile). Gibt die Option oder None zurück."""
        result = [None]
        sp = StackPanel()
        win = None
        buttons = []
        for o in options:
            b = button(o)
            b.HorizontalContentAlignment = HorizontalAlignment.Left
            b.Margin = Thickness(0, 0, 0, 6)
            b.Padding = Thickness(12, 7, 12, 7)
            sp.Children.Add(b)
            buttons.append((b, o))
        win, res = self._dialog(message, sp, [(u"Abbrechen", None, False)], title=title)
        for b, o in buttons:
            b.Click += (lambda v: (lambda s, e: (result.__setitem__(0, v), win.Close())))(o)
        win.ShowDialog()
        return result[0]

    def ask_for_one_item(self, items, prompt=None, title=None, **kwargs):
        return self.command_switch(items, message=prompt, title=title)

    def ask_for_string(self, default=u"", prompt=None, title=None, **kwargs):
        tb = TextBox()
        tb.Text = default or u""
        tb.Padding = Thickness(4, 3, 4, 3)
        tb.BorderBrush = LINE
        win, res = self._dialog(prompt, tb, [(u"OK", True, True), (u"Abbrechen", None, False)], title=title)
        win.Loaded += lambda s, e: (tb.Focus(), tb.SelectAll())
        win.ShowDialog()
        return tb.Text if res[0] else None

    def select_from_list(self, labels, title=None, button_name=u"OK", multiselect=True,
                         width=640, height=560, **kwargs):
        """Liste mit Suchfeld und Häkchen. Gibt die gewählten Einträge (Liste) oder None zurück."""
        checked = set()
        dp = DockPanel()
        tools = DockPanel()
        tools.Margin = Thickness(0, 0, 0, 6)
        DockPanel.SetDock(tools, Dock.Top)
        none_b = small_button(u"Keine")
        all_b = small_button(u"Alle")
        DockPanel.SetDock(none_b, Dock.Right)
        DockPanel.SetDock(all_b, Dock.Right)
        search = TextBox()
        search.Padding = Thickness(4, 3, 4, 3)
        search.BorderBrush = LINE
        search.ToolTip = u"Suchen"
        tools.Children.Add(none_b)
        tools.Children.Add(all_b)
        tools.Children.Add(search)
        info = text(u"", 11, color=MUTED)
        info.Margin = Thickness(0, 6, 0, 0)
        DockPanel.SetDock(info, Dock.Bottom)
        lb = ListBox()
        lb.BorderBrush = LINE
        dp.Children.Add(tools)
        dp.Children.Add(info)
        dp.Children.Add(lb)
        dp.Height = height - 160

        def update_info():
            info.Text = u"{} von {} gewählt".format(len(checked), len(labels))

        def fill():
            q = (search.Text or u"").strip().lower()
            lb.Items.Clear()
            for l in labels:
                if q and q not in l.lower():
                    continue
                cb = CheckBox()
                cb.Content = l
                cb.IsChecked = l in checked
                cb.Margin = Thickness(2, 2, 2, 2)
                cb.Checked += (lambda v: (lambda s, e: (checked.add(v), update_info())))(l)
                cb.Unchecked += (lambda v: (lambda s, e: (checked.discard(v), update_info())))(l)
                lb.Items.Add(cb)
            update_info()

        def set_all(on):
            q = (search.Text or u"").strip().lower()
            for l in labels:
                if not q or q in l.lower():
                    (checked.add if on else checked.discard)(l)
            fill()

        search.TextChanged += lambda s, e: fill()
        all_b.Click += lambda s, e: set_all(True)
        none_b.Click += lambda s, e: set_all(False)
        fill()
        win, res = self._dialog(None, dp, [(button_name, True, True), (u"Abbrechen", None, False)],
                                width=width, title=title)
        win.Loaded += lambda s, e: search.Focus()
        win.ShowDialog()
        if not res[0]:
            return None
        return [l for l in labels if l in checked]
