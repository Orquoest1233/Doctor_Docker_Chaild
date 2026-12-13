"""DoctorDocker – barra de paneles tipo Photoshop para Krita.

Esta clase es la lógica de la barra y de los paneles flotantes. Cada instancia
gestiona su propio conjunto de paneles (`entries`) y sus propias opciones,
guardadas bajo un namespace distinto por `bar_index`.

  * common.py   compatibilidad PyQt5/PyQt6, ajustes guardados y utilidades
  * widgets.py  botones, contenedor de la barra, pestañas de grupo y diálogo
Decisiones de rendimiento: paneles en caché, flyouts ya flotantes (solo se
mueven y muestran), ventana sin activar y filtro de ratón solo si hace falta.
"""

import time

from krita import DockWidget

from .common import (
    BAR_W_COMPACT, BAR_W_EXPANDED, BTN, BTN_H, CustomContextMenu,
    DEFAULT_OPTS, FLYOUT_H, FLYOUT_W, QApplication, QCursor, QMenu, QObject,
    QPoint, QRect, QTimer, QToolTip, QVBoxLayout, QWidget, SEP, STYLE,
    STYLE_EXPANDED, _Accept, _AlignHCenter, _AreaBottom, _AreaLeft,
    _AreaRight, _AreaTop, _Expanding, _Fixed, _Horizontal, _MAXW,
    _MousePress, _NoActivate, _NoFocus, _TabletPress, _alive, _docks, _load,
    _load_opts, _mw, _normalize, _save, _save_opts,
)
from .widgets import (
    ConfigDialog, _BarButton, _BarContainer, _DragButton, _GroupTitle,
)


# ------------------------------------------------- filtro de clics compartido
class _ClickWatcher(QObject):
    """Un único filtro de eventos para TODAS las barras (en vez de uno por
    barra): Python se ejecuta una sola vez por evento de la aplicación."""

    def __init__(self):
        super().__init__()
        self.users = []
        self.installed = False

    def eventFilter(self, obj, event):
        try:
            t = event.type()
            if t == _MousePress or t == _TabletPress:
                for u in list(self.users):
                    if _alive(u):
                        u._maybe_autoclose()
        except Exception:
            pass
        return False  # nunca consumimos el evento


_watcher = None


def _get_watcher():
    global _watcher
    if _watcher is None:
        _watcher = _ClickWatcher()
    return _watcher


# ------------------------------------------------- DoctorDockerDocker
class DoctorDockerDocker(DockWidget):
    # Instancias vivas: se usan para que el autocierre no dispare cuando
    # el clic cae sobre OTRA barra DoctorDocker.
    _instances = []

    def __init__(self, bar_index=0):
        super().__init__()
        self._bar_index = bar_index
        self.setWindowTitle(
            "DoctorDocker" if bar_index == 0
            else "DoctorDocker {}".format(bar_index)
        )
        self._entries = []
        self._opts = dict(DEFAULT_OPTS)
        self._btns = {}          # objectName -> QToolButton
        self._built = False
        self._miss = {}          # objectName -> instante del último fallo al buscarlo
        self._dock_cache = {}    # objectName -> QDockWidget (evita findChildren)
        self._resize_next = False
        self._first_build = True
        self._slot_of = {}       # panel -> botón de la barra al que pertenece
        self._slot_members = {}  # botón -> [paneles] (más de uno = grupo)
        self._rows = []          # (primera, última, widget, clave) para arrastrar
        self._active = {}        # botón de grupo -> panel visible del grupo
        self._titled = {}        # panel -> (dock, título con pestañas)
        self._placed = {}        # panel -> última posición que le dimos

        # Limpiar instancias cerradas y registrarnos
        DoctorDockerDocker._instances = [
            i for i in DoctorDockerDocker._instances if _alive(i)
        ]
        DoctorDockerDocker._instances.append(self)

        self._widget = _BarContainer(self)
        self._widget.setSizePolicy(_Expanding, _Expanding)
        self.setWidget(self._widget)

        self._layout = QVBoxLayout(self._widget)
        self._layout.setContentsMargins(4, 4, 4, 4)
        self._layout.setSpacing(3)

        QTimer.singleShot(500, self._build)

    # ------------------------------------------------- construcción
    def _clear_layout(self):
        while self._layout.count():
            item = self._layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self._btns = {}

    def _build(self):
        if self._built:
            return
        if _mw() is None:
            QTimer.singleShot(500, self._build)
            return
        self._built = True

        self._clear_layout()
        self._entries = _load(self._bar_index)
        self._opts = _load_opts(self._bar_index)
        expanded = self._opts["expanded"]
        self._widget.setStyleSheet(STYLE_EXPANDED if expanded else STYLE)
        self._apply_width()

        # Botón colapsar / expandir (arriba, como en Photoshop)
        toggle = self._make_button(
            "»" if not expanded else "«",
            "Expandir barra" if not expanded else "Contraer barra",
            "Paneles" if expanded else "",
        )
        toggle.clicked.connect(self._toggle_expanded)
        self._add_widget(toggle)
        self._add_separator()

        self._rows, self._slot_of, self._slot_members = [], {}, {}
        entries, i = self._entries, 0
        while i < len(entries):
            e = entries[i]
            key = e["objectName"]
            if key == SEP:
                self._rows.append((i, i, self._add_separator(), None))
                i += 1
                continue
            j = i + 1
            if e.get("group"):
                while j < len(entries) and entries[j].get("group") == e["group"]:
                    j += 1
            block = entries[i:j]
            members = [x["objectName"] for x in block]
            self._slot_members[key] = members
            for m in members:
                self._slot_of[m] = key
            tip = " · ".join(x["title"] for x in block)
            label = "" if not expanded else (
                e["title"] if len(block) == 1
                else "{} +{}".format(e["title"], len(block) - 1))
            b = self._make_button(e["emoji"], tip, label)
            b.setCheckable(True)
            b.drag_key = key
            b.clicked.connect(lambda _, k=key: self._toggle(k))
            b.setContextMenuPolicy(CustomContextMenu)
            b.customContextMenuRequested.connect(
                lambda pos, k=key: self._button_menu(k, pos))
            self._add_widget(b)
            self._btns[key] = b
            self._rows.append((i, j - 1, b, key))
            i = j

        self._layout.addStretch(1)

        gear = self._make_button("⚙", "Configurar DoctorDocker",
                                 "Configurar" if expanded else "")
        gear.clicked.connect(self._open_config)
        self._add_widget(gear)

        self._prepare_docks()
        self._first_build = False

        self._update_filter()

    def _apply_width(self):
        """Compacto: ancho fijo y estrecho. Expandido: ancho libre."""
        mw = _mw()
        horizontal = True
        try:
            area = mw.dockWidgetArea(self) if mw else None
            horizontal = area in (_AreaLeft, _AreaRight, None)
        except Exception:
            pass
        if not horizontal:
            self._widget.setMinimumWidth(0)
            self._widget.setMaximumWidth(_MAXW)
            return
        if self._opts["expanded"]:
            self._widget.setMinimumWidth(130)
            self._widget.setMaximumWidth(_MAXW)
            width = BAR_W_EXPANDED
        else:
            self._widget.setFixedWidth(BAR_W_COMPACT)
            width = BAR_W_COMPACT
        if self._resize_next:
            self._resize_next = False
            QTimer.singleShot(0, lambda w=width: self._resize_dock(w))

    def _resize_dock(self, width):
        try:
            mw = _mw()
            if mw is not None and not self.isFloating():
                mw.resizeDocks([self], [width], _Horizontal)
        except Exception:
            pass

    def _add_widget(self, w):
        if self._opts["expanded"]:
            self._layout.addWidget(w)
        else:
            self._layout.addWidget(w, alignment=_AlignHCenter)

    def _add_separator(self):
        line = QWidget()
        line.setFixedHeight(1)
        line.setStyleSheet("background: palette(mid);")
        line.setSizePolicy(_Expanding, _Fixed)
        self._layout.addSpacing(8)
        self._layout.addWidget(line)
        self._layout.addSpacing(8)
        return line

    def _make_button(self, icon, tip, label=""):
        if self._opts["expanded"]:
            b = _BarButton(icon, label or tip)
            b.setSizePolicy(_Expanding, _Fixed)
            b.setFixedHeight(BTN_H)
        else:
            b = _DragButton()
            b.setText(icon)
            b.setFixedSize(BTN, BTN)
            f = b.font()
            f.setPointSize(13)
            b.setFont(f)
        b.setToolTip(tip)
        b.setFocusPolicy(_NoFocus)  # no roba el foco al lienzo
        return b

    def _toggle_expanded(self):
        self._opts["expanded"] = not self._opts["expanded"]
        _save_opts(self._opts, self._bar_index)
        self._resize_next = True
        self._rebuild()

    def _rebuild(self):
        self._built = False
        self._build()

    def _prepare_docks(self):
        """Engancha la visibilidad de cada panel y los oculta al iniciar."""
        self._clear_titles()
        for e in self._entries:
            key = e["objectName"]
            if key == SEP:
                continue
            dock = self._find_dock(key)
            if dock is None:
                continue
            self._hook(dock, key)
            try:
                if (self._first_build and self._opts["hide_docked"]
                        and not dock.isFloating()):
                    dock.hide()
                    # Ya flotante: abrirlo después solo lo mueve y lo muestra
                    dock.setFloating(True)
            except RuntimeError:
                pass
        self._setup_titles()
        for slot in self._slot_members:
            self._set_checked(slot, self._slot_open(slot))

    def _hook(self, dock, key):
        # Un panel puede cambiar de barra: se recuerda qué barras ya lo escuchan
        owners = getattr(dock, "_dd_hooked", None)
        if not isinstance(owners, set):
            owners = set()
            try:
                dock._dd_hooked = owners
            except Exception:
                return
        if self._bar_index in owners:
            return
        try:
            owners.add(self._bar_index)
            dock.visibilityChanged.connect(
                lambda visible, k=key: self._on_vis(k, visible)
            )
        except Exception:
            pass

    # ------------------------------------------------- lógica de paneles
    def _find_dock(self, key):
        d = self._dock_cache.get(key)
        if d is not None and _alive(d):
            return d
        # Panel inexistente: no repetir la búsqueda completa en cada llamada
        if time.monotonic() - self._miss.get(key, -10.0) < 1.0:
            return None
        for d in _docks():
            if d.objectName() == key or d.windowTitle() == key:
                self._dock_cache[key] = d
                self._miss.pop(key, None)
                return d
        self._miss[key] = time.monotonic()
        return None

    def _arrange_flyouts(self, include=None, only=False):
        """Coloca los paneles abiertos en fila (o apilados) junto a la barra.

        Siguen el orden de los botones; al cerrar uno, los demás ocupan su hueco.
        Un panel que el usuario movió a mano se respeta hasta que se cierre.
        `include`: panel aún oculto que se va a abrir (se coloca antes de mostrarlo).
        `only`: contar solo ese panel (los demás se van a cerrar).
        """
        try:
            docks = [(k, d) for k, d in self._strip_docks(include)
                     if not only or k == include]
            if not docks:
                return
            mw = _mw()
            if mw is None:
                return
            area = mw.dockWidgetArea(self)
            origin = self.mapToGlobal(self.rect().topLeft())
            gap = 2

            if area == _AreaRight:
                x, y = origin.x(), origin.y()
            elif area == _AreaTop:
                x, y = origin.x(), origin.y() + self.height()
            elif area == _AreaBottom:
                x, y = origin.x(), origin.y()
            else:  # izquierda (por defecto)
                x, y = origin.x() + self.width(), origin.y()

            g = None
            app = QApplication.instance()
            if app is not None:
                try:
                    screen = app.screenAt(origin) or app.primaryScreen()
                    g = screen.availableGeometry() if screen else None
                except Exception:
                    g = None

            # Apilado hacia abajo (solo con la barra a izquierda o derecha):
            # si el siguiente no cabe en pantalla, empieza otra columna.
            stack = bool(self._opts.get("stack_down")) and \
                area not in (_AreaTop, _AreaBottom)
            y0, col_w = y, 0

            for k, d in docks:
                if self._moved_by_user(k, d):
                    continue
                fg = d.frameGeometry() if d.isVisible() else d.geometry()
                fw, fh = fg.width(), fg.height()
                if stack:
                    if g is not None and y > y0 and y + fh - 1 > g.bottom():
                        x += -(col_w + gap) if area == _AreaRight else (col_w + gap)
                        y, col_w = y0, 0
                    px = x - fw if area == _AreaRight else x
                    py = y
                    y += fh + gap
                    col_w = max(col_w, fw)
                elif area == _AreaRight:
                    px, py = x - fw, y
                    x = px - gap
                elif area == _AreaBottom:
                    px, py = x, y - fh
                    x += fw + gap
                else:
                    px, py = x, y
                    x += fw + gap
                if g is not None:
                    px = max(g.left(), min(px, g.right() - fw + 1))
                    py = max(g.top(), min(py, g.bottom() - fh + 1))
                d.move(px, py)
                self._placed[k] = d.pos()
        except RuntimeError:
            pass

    def _moved_by_user(self, key, dock):
        p = self._placed.get(key)
        return (p is not None and dock.isVisible()
                and (dock.pos() - p).manhattanLength() > 3)

    def _strip_docks(self, include=None):
        """Paneles de la barra abiertos como flyout (más `include`, aún oculto)."""
        out = []
        for e in self._entries:
            if e["objectName"] == SEP:
                continue
            d = self._find_dock(e["objectName"])
            if d is None:
                continue
            try:
                if (d.isVisible() and d.isFloating()) or e["objectName"] == include:
                    out.append((e["objectName"], d))
            except RuntimeError:
                continue
        return out

    def _close_flyouts(self, except_key=None):
        keep = self._slot_of.get(except_key, except_key)
        for k, d in self._strip_docks():
            if self._slot_of.get(k, k) == keep:
                continue
            try:
                d.hide()
            except RuntimeError:
                pass

    def _slot_open(self, slot, skip=None):
        """True si algún panel del botón `slot` está visible."""
        for k in self._slot_members.get(slot, [slot]):
            if k == skip:
                continue
            d = self._find_dock(k)
            try:
                if d is not None and d.isVisible():
                    return True
            except RuntimeError:
                pass
        return False

    def _toggle(self, slot):
        members = self._slot_members.get(slot) or [slot]
        opened = []
        for k in members:
            d = self._find_dock(k)
            try:
                if d is not None and d.isVisible():
                    opened.append(d)
            except RuntimeError:
                pass
        if opened:
            for d in opened:
                try:
                    d.hide()
                except RuntimeError:
                    pass
            self._set_checked(slot, False)
            return
        key = self._active.get(slot)
        self._open_dock(slot, key if key in members else members[0])

    def _open_dock(self, slot, key):
        dock = self._find_dock(key)
        if dock is None:
            self._set_checked(slot, False)
            b = self._btns.get(slot)
            if b is not None and _alive(b):
                QToolTip.showText(b.mapToGlobal(QPoint(b.width(), 0)),
                                  "Panel no disponible: {}".format(key), b)
            return
        self._active[slot] = key

        try:
            first = not dock.isFloating()
            if first:
                dock.hide()
                dock.setFloating(True)
            if dock.width() < 100 or dock.height() < 100:
                dock.resize(FLYOUT_W, FLYOUT_H)

            # Colocarlo ANTES de mostrarlo: no salta desde su posición anterior
            self._placed.pop(key, None)
            self._arrange_flyouts(include=key, only=self._opts["exclusive"])

            # Mostrar sin activar: la ventana principal no pierde el foco
            # (evita repintados y mantiene los atajos del lienzo)
            dock.setAttribute(_NoActivate, True)
            dock.show()
            dock.raise_()
            self._placed[key] = dock.pos()

            # Cerrar los demás DESPUÉS de mostrar este: el cambio se ve instantáneo
            if self._opts["exclusive"]:
                self._close_flyouts(except_key=key)

            if first:
                # El tamaño real solo se conoce tras mostrarse (solo la primera vez)
                QTimer.singleShot(0, self._arrange_flyouts)
        except RuntimeError:
            return

        self._hook(dock, key)
        self._set_checked(slot, True)
        self._update_filter()

    def _on_vis(self, key, visible):
        slot = self._slot_of.get(key, key)
        if not visible:
            self._placed.pop(key, None)
        self._set_checked(slot, True if visible else self._slot_open(slot, skip=key))
        QTimer.singleShot(0, self._after_vis)  # diferido: no tocar filtros dentro de un evento

    def _after_vis(self):
        self._update_filter()
        self._arrange_flyouts()  # al cerrar uno, los demás ocupan su hueco

    def _set_checked(self, key, state):
        b = self._btns.get(key)
        if b is None or not _alive(b):
            return
        b.blockSignals(True)
        b.setChecked(bool(state))
        b.blockSignals(False)

    # ------------------------------------------------- pestañas de grupo
    def _clear_titles(self):
        for dock, w in list(self._titled.values()):
            try:
                if _alive(dock):
                    dock.setTitleBarWidget(None)
                if _alive(w):
                    w.deleteLater()
            except (RuntimeError, TypeError):
                pass
        self._titled = {}

    def _setup_titles(self):
        """Cada panel de un grupo muestra pestañas con todos sus compañeros."""
        for slot, members in self._slot_members.items():
            if len(members) < 2:
                continue
            titles = [next((e["title"] for e in self._entries
                            if e["objectName"] == m), m) for m in members]
            for i, key in enumerate(members):
                dock = self._find_dock(key)
                if dock is None:
                    continue
                w = _GroupTitle(
                    titles, i,
                    lambda idx, s=slot, ms=members: self._tab_clicked(s, ms[idx]),
                    lambda k=key: self._close_dock(k))
                dock.setTitleBarWidget(w)
                self._titled[key] = (dock, w)

    def _tab_clicked(self, slot, new_key):
        # diferido: el panel actual se oculta fuera de su propio evento de clic
        QTimer.singleShot(0, lambda: self._switch_tab(slot, new_key))

    def _close_dock(self, key):
        d = self._find_dock(key)
        if d is not None:
            try:
                d.hide()
            except RuntimeError:
                pass

    def _switch_tab(self, slot, new_key):
        """Muestra otro panel del grupo en el mismo sitio y con el mismo tamaño."""
        try:
            new = self._find_dock(new_key)
            if new is None:
                return
            members = self._slot_members.get(slot, [])
            old, old_key = None, None
            for k in members:
                d = self._find_dock(k)
                if d is not None and d is not new and d.isVisible():
                    old, old_key = d, k
                    break
            for k in members:  # cada barra vuelve a marcar su propio panel
                t = self._titled.get(k)
                if t is not None and _alive(t[1]):
                    t[1].reset()
            if old is None and new.isVisible():
                return
            self._active[slot] = new_key
            if not new.isFloating():
                new.hide()
                new.setFloating(True)
            if old is not None:
                new.resize(old.size())
                new.move(old.pos())
            elif new.width() < 100 or new.height() < 100:
                new.resize(FLYOUT_W, FLYOUT_H)
            new.setAttribute(_NoActivate, True)
            new.show()
            new.raise_()
            if old is not None:
                if old_key in self._placed:
                    self._placed[new_key] = self._placed[old_key]
                old.hide()
            self._hook(new, new_key)
            self._set_checked(slot, True)
        except RuntimeError:
            pass

    # ------------------------------------------------- reordenar y agrupar
    def _slot_entries(self, key):
        """Entradas que forman el botón `key` (un panel o un grupo completo)."""
        e = next((x for x in self._entries if x["objectName"] == key), None)
        if e is None:
            return []
        g = e.get("group")
        return [x for x in self._entries if x.get("group") == g] if g else [e]

    def _slot_title(self, slot):
        return " · ".join(x["title"] for x in self._slot_entries(slot))

    def _drop_target(self, y, src):
        """Qué pasaría al soltar a la altura `y`:
        ("group", botón, rect) · ("move", índice, rect) · ("none", 0, None)."""
        bar_w = self._widget.width()
        for first, last, w, key in self._rows:
            top, h = w.y(), w.height()
            if y >= top + h:
                continue
            if key is not None and top + h * 0.25 <= y <= top + h * 0.75:
                if key == src:
                    return ("none", 0, None)
                return ("group", key, w.geometry())
            if y < top + h / 2.0:
                return ("move", first, QRect(4, top - 2, bar_w - 8, 2))
            return ("move", last + 1, QRect(4, top + h + 1, bar_w - 8, 2))
        if self._rows:
            _f, last, w, _k = self._rows[-1]
            return ("move", last + 1, QRect(4, w.y() + w.height() + 1, bar_w - 8, 2))
        return ("none", 0, None)

    def _apply_drop(self, src, mode, target):
        if mode == "group":
            self._group_onto(src, target)
        else:
            self._move_entry(src, target)

    def _move_entry(self, key, idx):
        block = self._slot_entries(key)
        if not block:
            return
        ids = set(id(x) for x in block)
        before = sum(1 for i, x in enumerate(self._entries)
                     if i < idx and id(x) in ids)
        rest = [x for x in self._entries if id(x) not in ids]
        pos = max(0, min(len(rest), idx - before))
        new = rest[:pos] + block + rest[pos:]
        if [id(x) for x in new] != [id(x) for x in self._entries]:
            self._entries = new
            _save(new, self._bar_index)
            self._rebuild()

    def _group_onto(self, src, dst):
        """Une el botón `src` al botón `dst` en un grupo con pestañas."""
        if src == dst:
            return
        sb, db = self._slot_entries(src), self._slot_entries(dst)
        if not sb or not db:
            return
        gid = db[0].get("group")
        if not gid:
            used = set(e.get("group") for e in self._entries)
            n = 1
            while "g{}".format(n) in used:
                n += 1
            gid = "g{}".format(n)
        for e in sb + db:
            e["group"] = gid
        ids = set(id(x) for x in sb)
        rest = [x for x in self._entries if id(x) not in ids]
        db_ids = set(id(y) for y in db)
        pos = max(i for i, x in enumerate(rest) if id(x) in db_ids) + 1
        rest[pos:pos] = sb
        self._entries = rest
        _save(rest, self._bar_index)
        self._rebuild()

    def _ungroup(self, slot):
        for e in self._slot_entries(slot):
            e.pop("group", None)
        _save(self._entries, self._bar_index)
        self._rebuild()

    def _button_menu(self, slot, pos):
        b = self._btns.get(slot)
        if b is None or not _alive(b):
            return
        menu = QMenu(b)
        act_split = None
        if len(self._slot_members.get(slot, [])) > 1:
            act_split = menu.addAction("Separar grupo")
        sub = menu.addMenu("Agrupar en pestañas con…")
        targets = {}
        for other in self._btns:
            if other != slot:
                targets[sub.addAction(self._slot_title(other))] = other
        sub.setEnabled(bool(targets))
        chosen = menu.exec(b.mapToGlobal(pos))
        if chosen is None:
            return
        # diferido: la barra se reconstruye fuera del evento del botón
        if act_split is not None and chosen is act_split:
            QTimer.singleShot(0, lambda: self._ungroup(slot))
        elif chosen in targets:
            QTimer.singleShot(0, lambda: self._group_onto(slot, targets[chosen]))

    # ------------------------------------------------- autocierre
    def _update_filter(self):
        """El filtro (compartido) solo existe mientras alguna barra tenga
        autocierre y flyouts abiertos."""
        try:
            app = QApplication.instance()
            if app is None:
                return
            w = _get_watcher()
            want = bool(self._opts.get("autoclose")) and bool(self._strip_docks())
            if want and self not in w.users:
                w.users.append(self)
            elif not want and self in w.users:
                w.users.remove(self)
            w.users[:] = [u for u in w.users if _alive(u)]
            if w.users and not w.installed:
                app.installEventFilter(w)
                w.installed = True
            elif not w.users and w.installed:
                app.removeEventFilter(w)
                w.installed = False
        except RuntimeError:
            pass

    def _maybe_autoclose(self):
        """Cierra los flyouts si el clic cae en la ventana principal fuera de la barra."""
        if QApplication.activePopupWidget() is not None:
            return                      # menú o desplegable abierto
        w = QApplication.widgetAt(QCursor.pos())
        mw = _mw()
        if w is None or mw is None or w.window() is not mw:
            return                      # clic en un flyout, diálogo u otra ventana
        if w is self or self.isAncestorOf(w):
            return                      # clic en la propia barra
        # Si el clic cae sobre OTRA barra DoctorDocker, no cerrar:
        # se considera "seguir dentro" de la familia de barras.
        for inst in DoctorDockerDocker._instances:
            if inst is self or not _alive(inst):
                continue
            try:
                if inst is w or inst.isAncestorOf(w):
                    return
            except RuntimeError:
                continue
        self._close_flyouts()

    # ------------------------------------------------- configuración
    def _open_config(self):
        self._close_flyouts()
        dlg = ConfigDialog(self._entries, self._opts, self._bar_index, self)
        if dlg.exec() != _Accept:
            return
        new_opts = dlg.options()
        if new_opts.get("expanded") != self._opts.get("expanded"):
            self._resize_next = True
        self._entries = _normalize(dlg.entries())  # grupos contiguos, sin grupos de 1
        _save(self._entries, self._bar_index)
        _save_opts(new_opts, self._bar_index)
        self._rebuild()

    def canvasChanged(self, canvas):
        pass