"""Nintendo DS Pokédex-style list delegates with mini Pokémon sprites, Poké Ball icon, and type pills."""

from __future__ import annotations

from PySide6.QtCore import QModelIndex, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QVBoxLayout,
)

from core.models import PokemonForm
from ui_desktop.app_state import SpriteManager

DS_POKEMON_ROLE = Qt.ItemDataRole.UserRole


def draw_mini_pokeball(
    painter: QPainter,
    cx: float,
    cy: float,
    radius: float,
    *,
    caught: bool,
    shiny: bool = False,
) -> None:
    """Draw a crisp Nintendo DS Pokédex mini Poké Ball capture indicator."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    rect = QRectF(cx - radius, cy - radius, radius * 2.0, radius * 2.0)

    if shiny:
        top_color = QColor("#facc15")
        bot_color = QColor("#fef9c3")
        line_color = QColor("#78350f")
    elif caught:
        top_color = QColor("#dc2626")
        bot_color = QColor("#f3f4f6")
        line_color = QColor("#111827")
    else:
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#4b5563"), 1.2))
        painter.drawEllipse(rect)
        painter.drawLine(int(cx - radius + 1), int(cy), int(cx + radius - 1), int(cy))
        painter.setBrush(QColor("#14171c"))
        painter.drawEllipse(QRectF(cx - 2.3, cy - 2.3, 4.6, 4.6))
        painter.restore()
        return

    # Top half (Crimson or Gold)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(top_color)
    painter.drawPie(rect, 0, 180 * 16)
    # Bottom half (White or Pale Gold)
    painter.setBrush(bot_color)
    painter.drawPie(rect, 180 * 16, 180 * 16)
    # Center band + outer border + center button
    painter.setPen(QPen(line_color, 1.3))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(rect)
    painter.drawLine(int(cx - radius + 1), int(cy), int(cx + radius - 1), int(cy))
    painter.setBrush(QColor("#ffffff"))
    painter.drawEllipse(QRectF(cx - 2.4, cy - 2.4, 4.8, 4.8))
    painter.restore()


def _draw_type_pills(
    painter: QPainter,
    types,
    x_start: int,
    cy: int,
    base_font: QFont,
    *,
    right_aligned_end: int | None = None,
) -> int:
    """Draw compact color-coded type pills and return final x coordinate."""
    badge_font = QFont(base_font)
    badge_font.setPointSize(7)
    badge_font.setBold(True)
    painter.setFont(badge_font)
    fm = painter.fontMetrics()

    pill_h = 18
    gap = 5
    widths = [max(44, fm.horizontalAdvance(t.name.upper()) + 12) for t in types]
    total_w = sum(widths) + gap * max(0, len(widths) - 1)

    cur_x = (right_aligned_end - total_w) if right_aligned_end is not None else x_start
    pill_y = cy - pill_h // 2

    for t, pw in zip(types, widths):
        pill_rect = QRectF(cur_x, pill_y, pw, pill_h)
        c = QColor(t.color_hex)
        bg = QColor(c)
        bg.setAlpha(55)
        painter.setBrush(bg)
        painter.setPen(QPen(c, 1.1))
        painter.drawRoundedRect(pill_rect, pill_h / 2.0, pill_h / 2.0)
        painter.setPen(QColor("#f9fafb"))
        painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, t.name.upper())
        cur_x += pw + gap
    return cur_x


class DsPokemonListDelegate(QStyledItemDelegate):
    """Nintendo DS Pokédex-style row delegate for Pokémon picker lists."""

    def __init__(
        self,
        sprites: SpriteManager | None = None,
        generation_id: int = 9,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._sprites = sprites
        self._gen_id = generation_id

    def set_generation_id(self, generation_id: int) -> None:
        self._gen_id = generation_id

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:  # noqa: N802
        return QSize(max(360, option.rect.width()), 50)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        mon: PokemonForm | None = index.data(DS_POKEMON_ROLE)
        if mon is None:
            super().paint(painter, option, index)
            return

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = option.rect.adjusted(4, 2, -4, -2)
        is_selected = bool(option.state & QStyle.StateFlag.State_Selected)
        is_hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)

        bg = QColor("#241418") if is_selected else (QColor("#20252d") if is_hovered else QColor("#181c22"))
        border = QColor("#dc2626") if is_selected else (QColor("#374151") if is_hovered else QColor("#252a33"))

        path = QPainterPath()
        path.addRoundedRect(QRectF(rect), 8.0, 8.0)
        painter.fillPath(path, bg)
        painter.setPen(QPen(border, 1.3 if is_selected else 1.0))
        painter.drawPath(path)

        # DS Pokédex active left cursor strip
        if is_selected:
            accent = QPainterPath()
            accent.addRoundedRect(QRectF(rect.left() + 1, rect.top() + 5, 3.5, rect.height() - 10), 2.0, 2.0)
            painter.fillPath(accent, QColor("#dc2626"))

        cy = rect.center().y()

        # 1. Mini Poké Ball capture icon
        ball_x = rect.left() + 18
        draw_mini_pokeball(painter, ball_x, cy, 6.5, caught=mon.caught, shiny=mon.shiny_caught)

        # 2. Mini Pokémon Sprite (40x40)
        sprite_x = rect.left() + 32
        if self._sprites is not None:
            rel = mon.shiny_path if mon.shiny_caught else mon.sprite_path
            pm = self._sprites.get_pixmap(
                rel,
                size=40,
                form_id=mon.form_id,
                generation_id=self._gen_id,
                shiny=mon.shiny_caught,
                fallback_name=mon.name,
                accent_hex=mon.type1.color_hex,
            )
            sx = sprite_x + (40 - pm.width()) // 2
            sy = cy - pm.height() // 2
            painter.drawPixmap(sx, sy, pm)

        # 3. Right-side BST (+ Level pill if caught)
        right_edge = rect.right() - 10
        stat_font = QFont(option.font)
        stat_font.setPointSize(8)
        stat_font.setBold(True)
        painter.setFont(stat_font)
        bst_text = f"BST {mon.bst}"
        bst_w = painter.fontMetrics().horizontalAdvance(bst_text) + 4
        bst_rect = QRect(right_edge - bst_w, rect.top(), bst_w, rect.height())
        painter.setPen(QColor("#9ca3af"))
        painter.drawText(bst_rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, bst_text)
        pills_right = right_edge - bst_w - 8

        # 4. Type Pills aligned cleanly before BST
        _draw_type_pills(painter, mon.types, 0, cy, option.font, right_aligned_end=pills_right)
        pills_est_w = 108 if mon.type2 else 56

        # 5. Pokédex Number + Species / Form Name + Nickname
        text_left = sprite_x + 48
        text_right = max(text_left + 80, pills_right - pills_est_w - 8)
        num_font = QFont(option.font)
        num_font.setPointSize(8)
        num_font.setBold(True)
        painter.setFont(num_font)
        num_w = painter.fontMetrics().horizontalAdvance(mon.dex_number_str) + 6
        painter.setPen(QColor("#9ca3af"))
        painter.drawText(
            QRect(text_left, rect.top(), num_w, rect.height()),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            mon.dex_number_str,
        )

        name_font = QFont(option.font)
        name_font.setPointSize(10)
        name_font.setBold(True)
        painter.setFont(name_font)
        name_str = mon.display_name
        if mon.nickname:
            name_str += f" «{mon.nickname}»"
        name_rect = QRect(text_left + num_w, rect.top(), max(40, text_right - (text_left + num_w)), rect.height())
        elided = painter.fontMetrics().elidedText(name_str, Qt.TextElideMode.ElideRight, name_rect.width())
        painter.setPen(QColor("#f3f4f6"))
        painter.drawText(name_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided)

        painter.restore()


class DsSpeciesCellDelegate(QStyledItemDelegate):
    """Nintendo DS Pokédex-style delegate for Column 0 (Poké Ball + Sprite + #Num + Name) in Tracker table."""

    def __init__(self, sprites: SpriteManager, generation_id: int = 9, parent=None) -> None:
        super().__init__(parent)
        self._sprites = sprites
        self._gen_id = generation_id

    def set_generation_id(self, generation_id: int) -> None:
        self._gen_id = generation_id

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        mon: PokemonForm | None = index.data(DS_POKEMON_ROLE)
        if mon is None:
            super().paint(painter, option, index)
            return

        # Let Qt draw row selection/alternating background first
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.text = ""
        style = opt.widget.style() if opt.widget else None
        if style is not None:
            style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = option.rect
        cy = rect.center().y()

        # 1. Mini Poké Ball indicator
        draw_mini_pokeball(painter, rect.left() + 14, cy, 6.0, caught=mon.caught, shiny=mon.shiny_caught)

        # 2. Crisp 36x36 mini Pokémon sprite
        rel = mon.shiny_path if mon.shiny_caught else mon.sprite_path
        pm = self._sprites.get_pixmap(
            rel,
            size=36,
            form_id=mon.form_id,
            generation_id=self._gen_id,
            shiny=mon.shiny_caught,
            fallback_name=mon.name,
            accent_hex=mon.type1.color_hex,
        )
        sprite_x = rect.left() + 26
        painter.drawPixmap(sprite_x + (36 - pm.width()) // 2, cy - pm.height() // 2, pm)

        # 3. #Num + Species Name
        text_x = sprite_x + 42
        num_font = QFont(option.font)
        num_font.setPointSize(8)
        num_font.setBold(True)
        painter.setFont(num_font)
        num_w = painter.fontMetrics().horizontalAdvance(mon.dex_number_str) + 6
        painter.setPen(QColor("#9ca3af"))
        painter.drawText(
            QRect(text_x, rect.top(), num_w, rect.height()),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            mon.dex_number_str,
        )

        name_font = QFont(option.font)
        name_font.setPointSize(9)
        name_font.setBold(True)
        painter.setFont(name_font)
        name_rect = QRect(text_x + num_w, rect.top(), max(30, rect.right() - (text_x + num_w) - 6), rect.height())
        elided = painter.fontMetrics().elidedText(mon.display_name, Qt.TextElideMode.ElideRight, name_rect.width())
        painter.setPen(QColor("#f3f4f6"))
        painter.drawText(name_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided)

        painter.restore()


class DsTypesCellDelegate(QStyledItemDelegate):
    """Paints color-coded mini type pills in Column 1 of Tracker table."""

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        mon: PokemonForm | None = index.data(DS_POKEMON_ROLE)
        if mon is None:
            super().paint(painter, option, index)
            return

        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.text = ""
        style = opt.widget.style() if opt.widget else None
        if style is not None:
            style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        _draw_type_pills(painter, mon.types, option.rect.left() + 6, option.rect.center().y(), option.font)
        painter.restore()


class DsPokemonPickerDialog(QDialog):
    """Nintendo DS Pokédex-style searchable Pokémon picker with sprites, Poké Ball icons, and type pills."""

    def __init__(
        self,
        items: list[PokemonForm],
        parent=None,
        *,
        sprites: SpriteManager | None = None,
        generation_id: int = 9,
        title: str = "Seleccionar Pokémon",
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(540, 580)
        self._items = items
        self._sprites = sprites
        self.selected_pokemon: PokemonForm | None = None

        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Buscar por #número, nombre, forma o tipo...")
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(lambda _t: self._filter())
        lay.addWidget(self._search)

        opt_row = QHBoxLayout()
        opt_row.setSpacing(12)
        self._only_caught = QCheckBox("Solo mis capturados (con mi build)")
        self._only_caught.toggled.connect(lambda _c: self._filter())
        opt_row.addWidget(self._only_caught)

        self._include_forms = QCheckBox("Incluir formas (Regionales / Megas / Gigamax)")
        self._include_forms.setChecked(True)
        self._include_forms.toggled.connect(lambda _c: self._filter())
        opt_row.addWidget(self._include_forms)
        opt_row.addStretch()
        lay.addLayout(opt_row)

        self._list = QListWidget()
        self._list.setMouseTracking(True)
        self._list.setUniformItemSizes(True)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.setSpacing(1)
        self._delegate = DsPokemonListDelegate(sprites=sprites, generation_id=generation_id, parent=self._list)
        self._list.setItemDelegate(self._delegate)
        self._list.itemDoubleClicked.connect(self._accept_item)
        lay.addWidget(self._list, stretch=1)

        if sprites is not None:
            sprites.sprite_loaded.connect(self._on_sprite_loaded)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept_selected)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

        self._filter()
        self._search.setFocus()

    def _on_sprite_loaded(self, _rel_path: str) -> None:
        self._list.viewport().update()

    def _filter(self) -> None:
        q = self._search.text().strip().lower()
        only_c = self._only_caught.isChecked()
        inc_forms = self._include_forms.isChecked()
        self._list.clear()
        for mon in self._items:
            if only_c and not mon.caught:
                continue
            if not inc_forms and not mon.is_default:
                continue
            type_str = " / ".join(t.name for t in mon.types)
            if (
                not q
                or q in mon.labeled_name.lower()
                or str(mon.species_id) == q
                or q in type_str.lower()
                or q in mon.nickname.lower()
                or q in mon.form_name.lower()
            ):
                item = QListWidgetItem(mon.labeled_name)
                item.setData(DS_POKEMON_ROLE, mon)
                self._list.addItem(item)
        if self._list.count() > 0:
            self._list.setCurrentRow(0)

    def _accept_item(self, item: QListWidgetItem) -> None:
        self.selected_pokemon = item.data(DS_POKEMON_ROLE)
        self.accept()

    def _accept_selected(self) -> None:
        cur = self._list.currentItem()
        if cur is not None:
            self.selected_pokemon = cur.data(DS_POKEMON_ROLE)
            self.accept()
