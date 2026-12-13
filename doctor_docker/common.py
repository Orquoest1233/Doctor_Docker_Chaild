"""Base común de DoctorDocker: compatibilidad PyQt5/PyQt6 (los demás módulos
importan de aquí las clases y constantes Qt), ajustes guardados y utilidades."""
import json

try:
    from PyQt5.QtWidgets import (
        QWidget, QVBoxLayout, QHBoxLayout, QToolButton, QDialog,
        QDialogButtonBox, QLabel, QListWidget, QLineEdit, QPushButton,
        QComboBox, QDockWidget, QApplication, QMessageBox, QSizePolicy,
        QCheckBox, QToolTip, QMenu, QTabBar,
    )
    from PyQt5.QtCore import (
        Qt, QPoint, QRect, QTimer, QEvent, QMimeData, QObject,
    )
    from PyQt5.QtGui import QCursor, QDrag
    _QT = 5
    _Accept = QDialog.Accepted
    _OkCancel = QDialogButtonBox.Ok | QDialogButtonBox.Cancel
    _AlignHCenter = Qt.AlignHCenter
    _Expanding = QSizePolicy.Expanding
    _Fixed = QSizePolicy.Fixed
    _TextOnly = Qt.ToolButtonTextOnly
    _AreaLeft = Qt.LeftDockWidgetArea
    _AreaRight = Qt.RightDockWidgetArea
    _Horizontal = Qt.Horizontal
    _NoFocus = Qt.NoFocus
    _DirectOnly = Qt.FindDirectChildrenOnly
    _MousePress = QEvent.MouseButtonPress
    _TabletPress = QEvent.TabletPress
    _AlignCenter = Qt.AlignCenter
    _Ignored = QSizePolicy.Ignored
    _ElideRight = Qt.ElideRight
    _Transparent = Qt.WA_TransparentForMouseEvents
    _NoActivate = Qt.WA_ShowWithoutActivating
    _LeftButton = Qt.LeftButton
    _MoveAction = Qt.MoveAction
    CustomContextMenu = Qt.CustomContextMenu
    _AreaTop = Qt.TopDockWidgetArea
    _AreaBottom = Qt.BottomDockWidgetArea
except ImportError:
    from PyQt6.QtWidgets import (
        QWidget, QVBoxLayout, QHBoxLayout, QToolButton, QDialog,
        QDialogButtonBox, QLabel, QListWidget, QLineEdit, QPushButton,
        QComboBox, QDockWidget, QApplication, QMessageBox, QSizePolicy,
        QCheckBox, QToolTip, QMenu, QTabBar,
    )
    from PyQt6.QtCore import (
        Qt, QPoint, QRect, QTimer, QEvent, QMimeData, QObject,
    )
    from PyQt6.QtGui import QCursor, QDrag
    _QT = 6
    _Accept = QDialog.DialogCode.Accepted
    _OkCancel = (QDialogButtonBox.StandardButton.Ok |
                 QDialogButtonBox.StandardButton.Cancel)
    _AlignHCenter = Qt.AlignmentFlag.AlignHCenter
    _Expanding = QSizePolicy.Policy.Expanding
    _Fixed = QSizePolicy.Policy.Fixed
    _TextOnly = Qt.ToolButtonStyle.ToolButtonTextOnly
    _AreaLeft = Qt.DockWidgetArea.LeftDockWidgetArea
    _AreaRight = Qt.DockWidgetArea.RightDockWidgetArea
    _Horizontal = Qt.Orientation.Horizontal
    _NoFocus = Qt.FocusPolicy.NoFocus
    _DirectOnly = Qt.FindChildOption.FindDirectChildrenOnly
    _MousePress = QEvent.Type.MouseButtonPress
    _TabletPress = QEvent.Type.TabletPress
    _AlignCenter = Qt.AlignmentFlag.AlignCenter
    _Ignored = QSizePolicy.Policy.Ignored
    _ElideRight = Qt.TextElideMode.ElideRight
    _Transparent = Qt.WidgetAttribute.WA_TransparentForMouseEvents
    _NoActivate = Qt.WidgetAttribute.WA_ShowWithoutActivating
    _LeftButton = Qt.MouseButton.LeftButton
    _MoveAction = Qt.DropAction.MoveAction
    CustomContextMenu = Qt.ContextMenuPolicy.CustomContextMenu
    _AreaTop = Qt.DockWidgetArea.TopDockWidgetArea
    _AreaBottom = Qt.DockWidgetArea.BottomDockWidgetArea

try:
    from PyQt5 import sip
except ImportError:
    from PyQt6 import sip

from krita import Krita

GROUP = "DoctorDocker"
KEY = "entries"
KEY_OPTS = "options"
SEP = "__sep__"          # objectName reservado para separadores
_MIME = "application/x-doctordocker-slot"
BTN = 34                 # lado del botón en modo compacto
BTN_H = 30               # alto del botón en modo expandido
FLYOUT_W, FLYOUT_H = 300, 400
BAR_W_COMPACT = BTN + 12  # ancho fijo de la barra en modo compacto
BAR_W_EXPANDED = 170      # ancho al expandir
_MAXW = 16777215

# Número de barras independientes disponibles.
# Cada una aparece en "Ventana → Dockers → DoctorDocker N".
# Las que no actives consumen casi nada (solo se crean vacías).
MAX_BARS = 4

DEFAULT_OPTS = {
    "expanded": False,    # icono + nombre
    "exclusive": True,    # un solo panel abierto a la vez
    "autoclose": False,   # cerrar al hacer clic en el lienzo
    "hide_docked": True,  # ocultar al iniciar los paneles de la barra
    "stack_down": False,  # apilar los paneles abiertos hacia abajo (en vez de en fila)
}

STYLE = """
QToolButton {
    border: none; border-radius: 4px; background: transparent; padding: 2px;
}
QToolButton:hover { background: palette(midlight); }
QToolButton:checked {
    background: palette(highlight); color: palette(highlighted-text);
}
"""
STYLE_EXPANDED = STYLE + "QToolButton:checked QLabel { color: palette(highlighted-text); }"

# (palabras clave en minúsculas, emoji)
_EMOJI_HINTS = [
    (("layer", "capa"), "🗂"),
    (("color", "colour", "palette", "paleta", "swatch"), "🎨"),
    (("brush", "preset", "pincel"), "🖌"),
    (("tool option", "opciones de herramienta"), "🛠"),
    (("history", "undo", "historial"), "🕘"),
    (("overview", "navigator", "vista general"), "🔍"),
    (("reference", "referencia"), "🖼"),
    (("animation", "timeline", "animaci"), "🎞"),
    (("channel", "canal"), "🎚"),
    (("pattern", "patr"), "🔳"),
    (("gradient", "degradado"), "🌈"),
    (("grid", "guide", "cuadr"), "▦"),
    (("log",), "📜"),
    (("task", "script", "recording"), "⚙"),
    (("storyboard", "comic", "vector", "shape"), "🧩"),
    (("text", "font", "texto"), "🔤"),
    (("mask", "selection", "selecc"), "◩"),
    (("assistant", "asistente"), "📐"),
]


def _guess_emoji(title, key=""):
    s = "{} {}".format(title, key).lower()
    for words, emoji in _EMOJI_HINTS:
        if any(w in s for w in words):
            return emoji
    return "▣"


# ---------------------------------------------------------------- helpers
def _mw():
    w = Krita.instance().activeWindow()
    return w.qwindow() if w else None


def _alive(widget):
    if widget is None:
        return False
    try:
        return not sip.isdeleted(widget)
    except Exception:
        return True


def _docks():
    """Todos los QDockWidget reales excepto las propias barras DoctorDocker."""
    mw = _mw()
    if not mw:
        return []
    try:
        docks = mw.findChildren(QDockWidget, "", _DirectOnly)
    except Exception:
        docks = []
    if not docks:  # respaldo: búsqueda recursiva
        docks = mw.findChildren(QDockWidget)
    out = []
    for d in docks:
        try:
            title = d.windowTitle()
            # Excluye TODAS las barras DoctorDocker (DoctorDocker, DoctorDocker 1…)
            if title and not title.startswith("DoctorDocker"):
                out.append(d)
        except RuntimeError:
            continue
    return out


def _pt(event):
    """Posición local del evento (PyQt5 y PyQt6)."""
    try:
        return event.position().toPoint()
    except AttributeError:
        return event.pos()


def _normalize(entries):
    """Los miembros de un grupo van contiguos; un grupo de uno deja de serlo."""
    out, seen = [], set()
    for e in entries:
        g = e.get("group")
        if not g:
            out.append(e)
        elif g not in seen:
            seen.add(g)
            out.extend(x for x in entries if x.get("group") == g)
    count = {}
    for e in out:
        if e.get("group"):
            count[e["group"]] = count.get(e["group"], 0) + 1
    for e in out:
        if e.get("group") and count[e["group"]] < 2:
            e.pop("group")
    return out


def _group(bar_id=0):
    """Namespace de ajustes para la barra `bar_id`.
    La barra 0 mantiene el nombre histórico `DoctorDocker` (compatibilidad)."""
    return GROUP if bar_id == 0 else "{}_{}".format(GROUP, bar_id)


def _load(bar_id=0):
    try:
        data = json.loads(Krita.instance().readSetting(_group(bar_id), KEY, "[]"))
    except Exception:
        return []
    if not isinstance(data, list):
        return []
    out = []
    for item in data:
        if isinstance(item, dict) and item.get("objectName"):
            d = {
                "objectName": str(item["objectName"]),
                "title": str(item.get("title") or item["objectName"]),
                "emoji": str(item.get("emoji") or "▣"),
            }
            if item.get("group") and d["objectName"] != SEP:
                d["group"] = str(item["group"])
            out.append(d)
    return _normalize(out)


def _save(entries, bar_id=0):
    Krita.instance().writeSetting(_group(bar_id), KEY, json.dumps(entries))


def _load_opts(bar_id=0):
    opts = dict(DEFAULT_OPTS)
    try:
        data = json.loads(
            Krita.instance().readSetting(_group(bar_id), KEY_OPTS, "{}"))
        if isinstance(data, dict):
            for k in DEFAULT_OPTS:
                if k in data:
                    opts[k] = bool(data[k])
    except Exception:
        pass
    return opts


def _save_opts(opts, bar_id=0):
    Krita.instance().writeSetting(_group(bar_id), KEY_OPTS, json.dumps(opts))