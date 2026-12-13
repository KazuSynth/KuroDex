"""Polished cross-platform Qt6 controls: SearchableComboBox, NoWheelComboBox, NoWheelSpinBox, HorizontalScrollArea."""

from __future__ import annotations

from core.i18n import tr
from ui_desktop.qt_compat import Qt, Signal
from ui_desktop.qt_compat import QWheelEvent
from ui_desktop.qt_compat import QComboBox, QCompleter, QFrame, QLabel, QScrollArea, QSpinBox, QVBoxLayout


class NoWheelComboBox(QComboBox):
    """QComboBox that ignores wheel events unless popped open, preventing stuck QScrollArea scrolling."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMaxVisibleItems(12)
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(8)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        event.ignore()


class NoWheelSpinBox(QSpinBox):
    """QSpinBox that never steals mouse-wheel events from a parent QScrollArea."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        event.ignore()


class SearchableComboBox(NoWheelComboBox):
    """Carbon/Crimson styled editable QComboBox with substring autocomplete (MatchContains)."""

    def __init__(self, placeholder: str = "Buscar...", parent=None) -> None:
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.NoInsert)
        self.setDuplicatesEnabled(False)

        line_edit = self.lineEdit()
        if line_edit is not None:
            line_edit.setPlaceholderText(placeholder)
            line_edit.setClearButtonEnabled(False)

        completer = QCompleter(self.model(), self)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setFilterMode(Qt.MatchContains)
        completer.setCompletionMode(QCompleter.PopupCompletion)
        completer.popup().setObjectName("completerPopup")
        completer.activated[str].connect(self._on_completer_activated)
        self.setCompleter(completer)
        self.currentIndexChanged.connect(self._reset_cursor_start)

    def _reset_cursor_start(self, _idx: int = 0) -> None:
        le = self.lineEdit()
        if le is not None:
            le.setCursorPosition(0)

    def setCurrentIndex(self, index: int) -> None:  # noqa: N802
        super().setCurrentIndex(index)
        self._reset_cursor_start()

    def _on_completer_activated(self, text: str) -> None:
        idx = self.findText(text, Qt.MatchFixedString)
        if idx >= 0:
            self.setCurrentIndex(idx)

    def focusOutEvent(self, event) -> None:  # noqa: N802
        # If the user typed partial text without picking, match or restore valid item
        if self.count() > 0:
            typed = self.currentText().strip()
            exact = self.findText(typed, Qt.MatchFixedString)
            if exact >= 0:
                self.setCurrentIndex(exact)
            else:
                contains = self.findText(typed, Qt.MatchContains)
                if contains >= 0 and typed:
                    self.setCurrentIndex(contains)
                else:
                    cur = max(0, self.currentIndex())
                    self.setEditText(self.itemText(cur))
        super().focusOutEvent(event)


class HorizontalScrollArea(QScrollArea):
    """Horizontal QScrollArea that smoothly converts vertical mouse wheel gestures into horizontal scroll."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        hbar = self.horizontalScrollBar()
        if hbar.maximum() <= 0:
            event.ignore()
            return
        delta = event.angleDelta().y() or event.angleDelta().x()
        if delta != 0:
            hbar.setValue(hbar.value() - int(delta * 0.6))
            event.accept()
            return
        super().wheelEvent(event)


class ClickableAbilityCard(QFrame):
    """Single clickable card showing an ability's role (Principal/Oculta), name, and effect description."""

    clicked = Signal(object)  # emits AbilityInfo

    def __init__(self, ability, *, is_hidden: bool, selected: bool, parent=None) -> None:
        super().__init__(parent)
        self._ability = ability
        self.setCursor(Qt.PointingHandCursor)

        if selected:
            self.setStyleSheet(
                "QFrame { background-color: #241418; border: 1.5px solid #dc2626; border-radius: 9px; }"
                "QLabel { border: none; background: transparent; }"
            )
        else:
            self.setStyleSheet(
                "QFrame { background-color: #1a1e24; border: 1px solid #262b34; border-radius: 9px; }"
                "QFrame:hover { background-color: #21262e; border-color: #4b5563; }"
                "QLabel { border: none; background: transparent; }"
            )

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 7, 10, 7)
        lay.setSpacing(2)

        role_tag = tr("ability_hidden") if is_hidden else tr("ability_primary")
        tag_color = "#facc15" if is_hidden else ("#ef4444" if selected else "#60a5fa")
        title_lbl = QLabel(
            f"<span style='color:{tag_color}; font-weight:700;'>[{role_tag}]</span> "
            f"<span style='color:#f3f4f6; font-weight:700;'>{ability.name}</span>"
        )
        title_lbl.setWordWrap(True)
        title_lbl.setStyleSheet("font-size: 12px;")
        lay.addWidget(title_lbl)

        desc_lbl = QLabel(ability.description or "Sin descripción registrada.")
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet(f"font-size: 11px; color: {'#e5e7eb' if selected else '#9ca3af'};")
        lay.addWidget(desc_lbl)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self._ability)
        super().mouseReleaseEvent(event)
