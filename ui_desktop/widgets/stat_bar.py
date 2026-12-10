"""Color-coded horizontal base-stat bar matching KuroDex Carbon/Crimson design."""

from __future__ import annotations

from PySide6.QtCore import QPropertyAnimation, Qt, QEasingCurve
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QWidget

STAT_COLORS: dict[str, str] = {
    "HP": "#22c55e",
    "ATQ": "#f97316",
    "DEF": "#eab308",
    "ATQ. ESP": "#3b82f6",
    "DEF. ESP": "#a855f7",
    "VEL": "#06b6d4",
}


class _AnimatedBar(QWidget):
    """Crisp rounded horizontal bar with smooth animation."""

    def __init__(self, color_hex: str, max_value: int = 200, parent=None) -> None:
        super().__init__(parent)
        self._color = QColor(color_hex)
        self._max_value = max_value
        self._value = 0
        self.setFixedHeight(8)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def get_value(self) -> int:
        return self._value

    def set_value(self, val: int) -> None:
        self._value = max(0, min(self._max_value, val))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self.rect()
        radius = r.height() / 2.0

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#222730"))
        painter.drawRoundedRect(r, radius, radius)

        ratio = min(1.0, self._value / float(self._max_value))
        fill_w = max(0, int(round(r.width() * ratio)))
        if fill_w > 0:
            painter.setBrush(self._color)
            painter.drawRoundedRect(r.x(), r.y(), fill_w, r.height(), radius, radius)
        painter.end()


class StatBarRow(QWidget):
    """Label + color-coded horizontal bar + exact numeric value."""

    def __init__(self, label: str, max_value: int = 180, parent=None) -> None:
        super().__init__(parent)
        color_hex = STAT_COLORS.get(label, "#dc2626")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 1, 0, 1)
        layout.setSpacing(8)

        self._name_lbl = QLabel(f"{label}:")
        self._name_lbl.setProperty("role", "muted")
        self._name_lbl.setFixedWidth(64)

        self._bar = _AnimatedBar(color_hex, max_value=max_value)

        self._val_lbl = QLabel("0")
        self._val_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._val_lbl.setFixedWidth(32)
        font = self._val_lbl.font()
        font.setBold(True)
        self._val_lbl.setFont(font)

        layout.addWidget(self._name_lbl)
        layout.addWidget(self._bar, stretch=1)
        layout.addWidget(self._val_lbl)

    def set_stat(self, value: int) -> None:
        self._bar.set_value(value)
        self._val_lbl.setText(str(value))
