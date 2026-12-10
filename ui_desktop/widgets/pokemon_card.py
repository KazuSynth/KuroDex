"""High-performance Model/View catalog card delegate (60 FPS, ZERO visible IDs)."""

from __future__ import annotations

from PySide6.QtCore import (
    QAbstractListModel,
    QEvent,
    QModelIndex,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QStyle, QStyledItemDelegate, QStyleOptionViewItem

from core.models import PokemonForm
from ui_desktop.app_state import SpriteManager

POKEMON_ROLE = Qt.ItemDataRole.UserRole + 1


class PokemonCatalogModel(QAbstractListModel):
    """Lightweight Qt list model holding PokemonForm dataclasses for QListView."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._items: list[PokemonForm] = []
        self._index_by_form_id: dict[int, int] = {}

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        if parent.isValid():
            return 0
        return len(self._items)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._items)):
            return None
        mon = self._items[index.row()]
        if role == POKEMON_ROLE:
            return mon
        if role == Qt.ItemDataRole.DisplayRole:
            return mon.labeled_name
        return None

    def set_items(self, items: list[PokemonForm]) -> None:
        self.beginResetModel()
        self._items = list(items)
        self._index_by_form_id = {m.form_id: idx for idx, m in enumerate(self._items)}
        self.endResetModel()

    def item_at(self, row: int) -> PokemonForm | None:
        if 0 <= row < len(self._items):
            return self._items[row]
        return None

    def row_for_form_id(self, form_id: int) -> int:
        return self._index_by_form_id.get(form_id, -1)

    def update_caught_state(self, form_id: int, caught: bool, shiny_caught: bool) -> None:
        row = self._index_by_form_id.get(form_id)
        if row is None:
            return
        mon = self._items[row]
        mon.caught = caught
        mon.shiny_caught = shiny_caught
        idx = self.index(row, 0)
        self.dataChanged.emit(idx, idx, [POKEMON_ROLE])


class PokemonCardDelegate(QStyledItemDelegate):
    """Paints clean Carbon/Crimson species cards with sprite, name, type pills, and capture star.

    Strictly obeys the Zero Visible IDs rule: no National/Regional number or SQLite ID is drawn.
    """

    star_clicked = Signal(int)  # emits form_id internally

    def __init__(self, sprites: SpriteManager, parent=None) -> None:
        super().__init__(parent)
        self._sprites = sprites
        self._generation_id = 5
        self._card_size = QSize(176, 174)

    def set_generation_id(self, generation_id: int) -> None:
        self._generation_id = generation_id

    def set_card_size(self, size: QSize) -> None:
        self._card_size = size

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:  # noqa: N802
        return self._card_size

    @staticmethod
    def _star_rect(card_rect: QRect) -> QRect:
        return QRect(card_rect.right() - 28, card_rect.top() + 8, 22, 22)

    @staticmethod
    def _star_polygon(center_x: float, center_y: float, outer_r: float, inner_r: float) -> QPolygonF:
        import math

        pts = []
        for i in range(10):
            angle = math.radians(-90 + i * 36)
            r = outer_r if i % 2 == 0 else inner_r
            pts.append(QPointF(center_x + r * math.cos(angle), center_y + r * math.sin(angle)))
        return QPolygonF(pts)

    def editorEvent(self, event, model, option, index) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
            card_rect = option.rect.adjusted(5, 5, -5, -5)
            star_rect = self._star_rect(card_rect).adjusted(-4, -4, 4, 4)
            pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
            if star_rect.contains(pos):
                mon: PokemonForm | None = index.data(POKEMON_ROLE)
                if mon is not None:
                    self.star_clicked.emit(mon.form_id)
                    return True
        return super().editorEvent(event, model, option, index)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        mon: PokemonForm | None = index.data(POKEMON_ROLE)
        if mon is None:
            return

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        card_rect = option.rect.adjusted(5, 5, -5, -5)
        is_selected = bool(option.state & QStyle.StateFlag.State_Selected)
        is_hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)

        # Card surface & border
        if is_selected:
            bg_color = QColor("#241418")
            border_color = QColor("#dc2626")
            border_width = 2.0
        elif is_hovered:
            bg_color = QColor("#20252d")
            border_color = QColor("#3f4654")
            border_width = 1.2
        else:
            bg_color = QColor("#1a1e24")
            border_color = QColor("#262b34")
            border_width = 1.0

        path = QPainterPath()
        path.addRoundedRect(QRectF(card_rect), 12.0, 12.0)
        painter.fillPath(path, bg_color)
        painter.setPen(QPen(border_color, border_width))
        painter.drawPath(path)

        # Optional compact form tag in top-left corner for Mega / Regional / G-Max / Special forms
        if not mon.is_default:
            tag_text, tag_hex = {
                "mega": ("MEGA", "#dc2626"),
                "gmax": ("G-MAX", "#a855f7"),
                "regional": ("REG", "#3b82f6"),
                "special": ("ESP", "#f59e0b"),
            }.get(mon.form_category, ("ALT", "#6b7280"))
            tag_font = QFont(option.font)
            tag_font.setPointSize(6)
            tag_font.setBold(True)
            painter.setFont(tag_font)
            tw = max(34, painter.fontMetrics().horizontalAdvance(tag_text) + 10)
            tag_rect = QRectF(card_rect.left() + 8, card_rect.top() + 8, tw, 16)
            tc = QColor(tag_hex)
            tbg = QColor(tc)
            tbg.setAlpha(60)
            painter.setBrush(tbg)
            painter.setPen(QPen(tc, 1.0))
            painter.drawRoundedRect(tag_rect, 6.0, 6.0)
            painter.setPen(QColor("#f9fafb"))
            painter.drawText(tag_rect, Qt.AlignmentFlag.AlignCenter, tag_text)

        # Capture star in top-right corner
        star_box = self._star_rect(card_rect)
        star_poly = self._star_polygon(star_box.center().x(), star_box.center().y(), 7.5, 3.4)
        if mon.shiny_caught:
            painter.setBrush(QColor("#facc15"))
            painter.setPen(QPen(QColor("#f59e0b"), 1.0))
        elif mon.caught:
            painter.setBrush(QColor("#dc2626") if is_selected else QColor("#22c55e"))
            painter.setPen(Qt.PenStyle.NoPen)
        else:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#6b7280"), 1.3))
        painter.drawPolygon(star_poly)

        # Historical sprite centered
        sprite_size = min(84, card_rect.height() - 78)
        pm = self._sprites.get_pixmap(
            mon.sprite_path,
            size=sprite_size,
            form_id=mon.form_id,
            generation_id=self._generation_id,
            shiny=False,
            fallback_name=mon.name,
            accent_hex=mon.type1.color_hex,
        )
        sx = card_rect.x() + (card_rect.width() - pm.width()) // 2
        sy = card_rect.y() + 14 + (sprite_size - pm.height()) // 2
        painter.drawPixmap(sx, sy, pm)

        # Pokédex Number + Species Name centered cleanly
        name_font = QFont(option.font)
        name_font.setPointSize(10)
        name_font.setBold(True)
        painter.setFont(name_font)
        painter.setPen(QColor("#f3f4f6"))
        name_rect = QRect(card_rect.x() + 6, card_rect.bottom() - 56, card_rect.width() - 12, 22)
        elided_name = painter.fontMetrics().elidedText(
            mon.labeled_name, Qt.TextElideMode.ElideRight, name_rect.width()
        )
        painter.drawText(name_rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, elided_name)

        # Type Pills centered below name
        badge_font = QFont(option.font)
        badge_font.setPointSize(7)
        badge_font.setBold(True)
        painter.setFont(badge_font)
        fm = painter.fontMetrics()

        types = mon.types
        pill_h = 18
        pill_gap = 6
        pill_widths = [max(44, fm.horizontalAdvance(t.name.upper()) + 14) for t in types]
        total_w = sum(pill_widths) + (pill_gap * (len(types) - 1))
        cur_x = card_rect.x() + (card_rect.width() - total_w) // 2
        pill_y = card_rect.bottom() - 28

        for t, pw in zip(types, pill_widths):
            pill_rect = QRectF(cur_x, pill_y, pw, pill_h)
            c = QColor(t.color_hex)
            bg = QColor(c)
            bg.setAlpha(55)
            painter.setBrush(bg)
            painter.setPen(QPen(c, 1.1))
            painter.drawRoundedRect(pill_rect, pill_h / 2.0, pill_h / 2.0)
            painter.setPen(QColor("#f9fafb"))
            painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, t.name.upper())
            cur_x += pw + pill_gap

        painter.restore()
