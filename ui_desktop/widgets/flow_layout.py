"""Standard Qt FlowLayout so TypeBadge pills wrap cleanly inside compact panels."""

from __future__ import annotations

from ui_desktop.qt_compat import QPoint, QRect, QSize, Qt
from ui_desktop.qt_compat import QLayout, QLayoutItem, QSizePolicy, QWidget


class FlowWidget(QWidget):
    """QWidget backed by FlowLayout that properly reports heightForWidth to parent layouts."""

    def __init__(self, h_spacing: int = 5, v_spacing: int = 5, parent=None) -> None:
        super().__init__(parent)
        self._flow = FlowLayout(self, margin=0, h_spacing=h_spacing, v_spacing=v_spacing)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

    @property
    def flow(self) -> FlowLayout:
        return self._flow

    def addWidget(self, widget: QWidget) -> None:  # noqa: N802
        self._flow.addWidget(widget)
        self.updateGeometry()

    def clear(self) -> None:
        self._flow.clear()
        self.updateGeometry()

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        return max(24, self._flow.heightForWidth(max(80, width)))

    def sizeHint(self) -> QSize:  # noqa: N802
        w = self.width() if self.width() > 80 else 185
        return QSize(w, self.heightForWidth(w))

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        w = self.width() if self.width() > 80 else 185
        return QSize(80, self.heightForWidth(w))


class FlowLayout(QLayout):
    """Horizontal wrapping layout for chips and TypeBadge pills."""

    def __init__(self, parent=None, margin: int = 0, h_spacing: int = 5, v_spacing: int = 5) -> None:
        super().__init__(parent)
        self._items: list[QLayoutItem] = []
        self._h_space = h_spacing
        self._v_space = v_spacing
        self.setContentsMargins(margin, margin, margin, margin)

    def addItem(self, item: QLayoutItem) -> None:  # noqa: N802
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int) -> QLayoutItem | None:  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def clear(self) -> None:
        while self._items:
            item = self.takeAt(0)
            if item is not None:
                widget = item.widget()
                if widget is not None:
                    widget.hide()
                    widget.setParent(None)
                    widget.deleteLater()

    def expandingDirections(self):  # noqa: N802
        return Qt.Orientations(0) if hasattr(Qt, "Orientations") else Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        size += QSize(m.left() + m.right(), m.top() + m.bottom())
        return size

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        m = self.contentsMargins()
        eff = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x = eff.x()
        y = eff.y()
        line_height = 0

        for item in self._items:
            hint = item.sizeHint()
            next_x = x + hint.width() + self._h_space
            if next_x - self._h_space > eff.right() and line_height > 0:
                x = eff.x()
                y = y + line_height + self._v_space
                next_x = x + hint.width() + self._h_space
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = next_x
            line_height = max(line_height, hint.height())

        return y + line_height - rect.y() + m.bottom()
