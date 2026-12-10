"""Official elemental Type Badge widget (pill style, high contrast)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QLabel, QSizePolicy

from core.models import TypeInfo


class TypeBadge(QLabel):
    """Compact pill badge showing a Pokémon's elemental type (and optional multiplier)."""

    def __init__(
        self,
        type_info: TypeInfo,
        *,
        multiplier_text: str = "",
        compact: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._type_info = type_info
        self._color = QColor(type_info.color_hex)
        label = type_info.name.upper()
        if multiplier_text:
            label = f"{label} {multiplier_text}"
        self.setText(label)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        font = QFont(self.font())
        font.setPointSize(8 if compact else 9)
        font.setBold(True)
        self.setFont(font)

        pad_x = 8 if compact else 10
        pad_y = 2 if compact else 3
        self.setContentsMargins(pad_x, pad_y, pad_x, pad_y)
        self.setMinimumHeight(20 if compact else 22)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(1, 1, -1, -1)
        bg = QColor(self._color)
        bg.setAlpha(48)
        border = QColor(self._color)
        border.setAlpha(215)

        painter.setBrush(bg)
        painter.setPen(QPen(border, 1.2))
        painter.drawRoundedRect(rect, rect.height() / 2.0, rect.height() / 2.0)

        painter.setPen(QColor("#f9fafb"))
        painter.setFont(self.font())
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text())
        painter.end()
