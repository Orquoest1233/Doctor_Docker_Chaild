"""Piezas de interfaz de DoctorDocker: botones arrastrables, contenedor de la
barra, título con pestañas de grupo y diálogo de configuración."""
from .common import (
    DEFAULT_OPTS, MAX_BARS, QApplication, QCheckBox, QComboBox, QDialog,
    QDialogButtonBox, QDrag, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QMimeData, QPoint, QPushButton, QTabBar, QTimer, QToolButton,
    QVBoxLayout, QWidget, SEP, _AlignCenter, _ElideRight, _Fixed, _Ignored,
    _LeftButton, _load, _MIME, _MoveAction, _NoFocus, _OkCancel, _Transparent,
    _docks, _guess_emoji, _pt,
)


# ------------------------------------------------------ botón expandido
class _DragButton(QToolButton):
    """Botón de la barra: si tiene `drag_key`, se puede arrastrar para reordenar."""
    drag_key = None
    _press = None

    def mousePressEvent(self, event):
        self._press = _pt(event) if event.button() == _LeftButton else None
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (self.drag_key and self._press is not None
                and (event.buttons() & _LeftButton)
                and (_pt(event) - self._press).manhattanLength()
                >= QApplication.startDragDistance()):
            self._press = None
            self._start_drag()
            return
        super().mouseMoveEvent(event)

    def _start_drag(self):
        mime = QMimeData()
        mime.setData(_MIME, self.drag_key.encode("utf-8"))
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.setPixmap(self.grab())
        drag.setHotSpot(QPoint(self.width() // 2, self.height() // 2))
        drag.exec(_MoveAction)
        try:
            self.setDown(False)
        except RuntimeError:
            pass


class _BarContainer(QWidget):
    """Contenedor de la barra: recibe los arrastres y dibuja el indicador."""

    def __init__(self, owner):
        super().__init__()
        self._owner = owner
        self._mode = None
        self.setAcceptDrops(True)
        self._mark = QWidget(self)
        self._mark.hide()

    def _src(self, e):
        md = e.mimeData()
        if md.hasFormat(_MIME):
            return bytes(md.data(_MIME)).decode("utf-8")
        return None

    def dragEnterEvent(self, e):
        if self._src(e) is not None:
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        src = self._src(e)
        if src is None:
            return
        e.acceptProposedAction()
        mode, _a, rect = self._owner._drop_target(_pt(e).y(), src)
        if mode == "none":
            self._mark.hide()
            return
        if mode != self._mode:
            self._mode = mode
            self._mark.setStyleSheet(
                "border: 2px solid palette(highlight); border-radius: 4px;"
                if mode == "group" else "background: palette(highlight);")
        self._mark.setGeometry(rect)
        self._mark.show()
        self._mark.raise_()

    def dragLeaveEvent(self, e):
        self._mark.hide()

    def dropEvent(self, e):
        self._mark.hide()
        src = self._src(e)
        if src is None:
            return
        mode, a, _r = self._owner._drop_target(_pt(e).y(), src)
        e.acceptProposedAction()
        if mode != "none":
            # diferido: la barra se reconstruye cuando termine el arrastre
            QTimer.singleShot(0, lambda: self._owner._apply_drop(src, mode, a))


class _GroupTitle(QWidget):
    """Título de un panel agrupado: pestañas con todos los miembros del grupo."""

    def __init__(self, titles, current, on_select, on_close):
        super().__init__()
        self._current = current
        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 2, 4, 0)
        lay.setSpacing(4)

        grip = QLabel("⠿")  # zona para arrastrar la ventana
        grip.setToolTip("Arrastrar")
        lay.addWidget(grip)

        self._tabs = QTabBar()
        self._tabs.setExpanding(False)
        self._tabs.setDrawBase(False)
        self._tabs.setUsesScrollButtons(True)
        self._tabs.setElideMode(_ElideRight)
        self._tabs.setFocusPolicy(_NoFocus)
        for t in titles:
            self._tabs.addTab(t)
        self._tabs.setCurrentIndex(current)
        self._tabs.currentChanged.connect(lambda i: on_select(i))
        lay.addWidget(self._tabs)
        lay.addStretch(1)

        close = QToolButton()
        close.setText("✕")
        close.setAutoRaise(True)
        close.setFocusPolicy(_NoFocus)
        close.clicked.connect(lambda _=False: on_close())
        lay.addWidget(close)

    def reset(self):
        """Vuelve a marcar la pestaña propia (tras cambiar de panel)."""
        self._tabs.blockSignals(True)
        self._tabs.setCurrentIndex(self._current)
        self._tabs.blockSignals(False)


class _BarButton(_DragButton):
    """Columna de icono fija + título alineado a la izquierda con elipsis."""
    _ICON_W = 26
    _PAD = 6

    def __init__(self, icon, title):
        super().__init__()
        self._title = title
        lay = QHBoxLayout(self)
        lay.setContentsMargins(self._PAD, 0, self._PAD, 0)
        lay.setSpacing(self._PAD)

        self._icon = QLabel(icon)
        self._icon.setFixedWidth(self._ICON_W)
        self._icon.setAlignment(_AlignCenter)
        f = self._icon.font()
        f.setPointSize(13)
        self._icon.setFont(f)

        self._text = QLabel(title)
        self._text.setSizePolicy(_Ignored, _Fixed)

        for lbl in (self._icon, self._text):
            lbl.setAttribute(_Transparent, True)  # los clics llegan al botón
        lay.addWidget(self._icon)
        lay.addWidget(self._text, 1)
        self._elide()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._elide()

    def _elide(self):
        avail = self.width() - 3 * self._PAD - self._ICON_W
        self._text.setText(self._text.fontMetrics().elidedText(
            self._title, _ElideRight, max(avail, 10)))


# ---------------------------------------------------------- ConfigDialog
class ConfigDialog(QDialog):
    def __init__(self, entries, opts, bar_index=0, parent=None):
        super().__init__(parent)
        self.setWindowTitle(
            "DoctorDocker – Configurar" if bar_index == 0
            else "DoctorDocker {} – Configurar".format(bar_index))
        self.resize(520, 520)
        self._bar_index = bar_index
        self._entries = [dict(e) for e in entries]
        self._opts = dict(opts)

        root = QVBoxLayout(self)
        root.addWidget(QLabel("Botones en la barra (arriba → abajo):"))

        self._list = QListWidget()
        self._list.currentRowChanged.connect(self._on_select)
        root.addWidget(self._list)

        # --- fila: etiqueta, mover, quitar
        row = QHBoxLayout()
        row.addWidget(QLabel("Icono:"))
        self._emoji = QLineEdit()
        self._emoji.setMaxLength(8)
        self._emoji.setFixedWidth(60)
        self._emoji.textChanged.connect(self._on_emoji)
        row.addWidget(self._emoji)
        for lbl, delta in (("▲", -1), ("▼", 1)):
            b = QPushButton(lbl)
            b.setFixedWidth(32)
            b.clicked.connect(lambda _, d=delta: self._move(d))
            row.addWidget(b)
        row.addStretch(1)
        rem = QPushButton("Quitar")
        rem.clicked.connect(self._remove)
        row.addWidget(rem)
        root.addLayout(row)

        # --- fila: añadir panel / separador
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Añadir panel:"))
        self._combo = QComboBox()
        row2.addWidget(self._combo, 1)
        add = QPushButton("＋ Añadir")
        add.clicked.connect(self._add)
        row2.addWidget(add)
        sep = QPushButton("── Separador")
        sep.clicked.connect(self._add_sep)
        row2.addWidget(sep)
        root.addLayout(row2)

        # --- opciones
        root.addWidget(QLabel("Opciones:"))
        self._chk = {}
        labels = [
            ("expanded", "Barra expandida (icono + nombre)"),
            ("exclusive", "Abrir un solo panel a la vez"),
            ("autoclose", "Cerrar los paneles al hacer clic en el lienzo"),
            ("hide_docked", "Ocultar los paneles de la barra al iniciar Krita"),
            ("stack_down", "Apilar los paneles abiertos hacia abajo (en vez de en fila)"),
        ]
        for k, text in labels:
            c = QCheckBox(text)
            c.setChecked(self._opts.get(k, DEFAULT_OPTS[k]))
            c.toggled.connect(lambda v, kk=k: self._opts.__setitem__(kk, v))
            root.addWidget(c)
            self._chk[k] = c

        btns = QDialogButtonBox(_OkCancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        root.addWidget(btns)

        self._refresh()

    def _refresh(self):
        self._list.clear()
        for e in self._entries:
            if e["objectName"] == SEP:
                self._list.addItem("──────  separador")
            else:
                self._list.addItem("{}  {}{}".format(
                    e.get("emoji", "▣"), e["title"],
                    "  ⧉" if e.get("group") else ""))

        used = {e["objectName"] for e in self._entries}
        used_titles = {e["title"] for e in self._entries}
        # Excluir paneles ya presentes en OTRAS barras DoctorDocker:
        # así un mismo panel nunca pertenece a dos barras (rompería las pestañas).
        for other in range(MAX_BARS):
            if other == self._bar_index:
                continue
            for e in _load(other):
                if e["objectName"] == SEP:
                    continue
                used.add(e["objectName"])
                used_titles.add(e["title"])

        self._combo.clear()
        for d in sorted(_docks(), key=lambda x: x.windowTitle().lower()):
            key = d.objectName() or d.windowTitle()
            title = d.windowTitle() or key
            if key in used or title in used_titles:
                continue
            self._combo.addItem(title, (key, title))

    def _on_select(self, row):
        is_real = 0 <= row < len(self._entries) and \
            self._entries[row]["objectName"] != SEP
        self._emoji.setEnabled(is_real)
        self._emoji.blockSignals(True)
        self._emoji.setText(self._entries[row]["emoji"] if is_real else "")
        self._emoji.blockSignals(False)

    def _on_emoji(self, text):
        row = self._list.currentRow()
        if 0 <= row < len(self._entries) and self._entries[row]["objectName"] != SEP:
            self._entries[row]["emoji"] = text
            self._list.item(row).setText("{}  {}{}".format(
                text, self._entries[row]["title"],
                "  ⧉" if self._entries[row].get("group") else ""))

    def _move(self, delta):
        row = self._list.currentRow()
        new = row + delta
        if 0 <= row < len(self._entries) and 0 <= new < len(self._entries):
            self._entries[row], self._entries[new] = (
                self._entries[new], self._entries[row]
            )
            self._refresh()
            self._list.setCurrentRow(new)

    def _add(self):
        data = self._combo.currentData()
        if not data:
            return
        key, title = data
        self._entries.append({
            "objectName": key, "title": title,
            "emoji": _guess_emoji(title, key),
        })
        self._refresh()
        self._list.setCurrentRow(len(self._entries) - 1)

    def _add_sep(self):
        row = self._list.currentRow()
        pos = row + 1 if row >= 0 else len(self._entries)
        self._entries.insert(pos, {"objectName": SEP, "title": "—", "emoji": ""})
        self._refresh()
        self._list.setCurrentRow(pos)

    def _remove(self):
        row = self._list.currentRow()
        if 0 <= row < len(self._entries):
            self._entries.pop(row)
            self._refresh()

    def entries(self):
        return self._entries

    def options(self):
        return self._opts