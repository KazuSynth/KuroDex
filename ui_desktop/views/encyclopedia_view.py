"""Quick-Reference Encyclopedia View: Move Dex, Item Dex, Ability Dex, and Natures Table (zero visible IDs)."""

from __future__ import annotations

from html import escape

from ui_desktop.qt_compat import (
    QAbstractItemView,
    QCheckBox,
    QColor,
    QComboBox,
    QFrame,
    QGridLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    Qt,
    QTimer,
    QVBoxLayout,
    QWidget,
)

from core.i18n import localize_item_category, localize_stat_name_full, tr
from core.models import AbilityInfo, GameContext, ItemInfo, MoveInfo
from ui_desktop.app_state import AppController

_ITEM_CATEGORY_KEYS = (
    "all",
    "held_battle",
    "berries",
    "evolution",
    "medicine",
    "balls",
    "training",
)
_NATURE_STAT_KEYS = ("atk", "def", "spa", "spd", "spe")
_ROMAN_GEN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII", 9: "IX"}


def _format_effect_prio(effect_chance: int | None, priority: int) -> str:
    """Format move secondary effect chance and priority compactly for table cells."""
    has_chance = effect_chance is not None and effect_chance > 0
    has_prio = priority != 0
    if has_chance and has_prio:
        return f"{effect_chance}% · {priority:+d}"
    if has_chance:
        return f"{effect_chance}%"
    if has_prio:
        return f"Prio {priority:+d}"
    return "—"


class EncyclopediaView(QWidget):
    """Integrated Move Dex, Item Dex, Ability Dex, and Natures reference respecting historical rules."""

    def __init__(self, controller: AppController, parent=None) -> None:
        super().__init__(parent)
        self._ctrl = controller
        self._compact_mode = False
        self._moves: list[MoveInfo] = []
        self._items: list[ItemInfo] = []
        self._abilities: list[AbilityInfo] = []

        # Lightweight 150ms debounce timers for instant search on low-end CPUs
        self._move_search_timer = QTimer(self)
        self._move_search_timer.setSingleShot(True)
        self._move_search_timer.setInterval(150)
        self._move_search_timer.timeout.connect(self._refresh_moves)

        self._item_search_timer = QTimer(self)
        self._item_search_timer.setSingleShot(True)
        self._item_search_timer.setInterval(150)
        self._item_search_timer.timeout.connect(self._refresh_items)

        self._ab_search_timer = QTimer(self)
        self._ab_search_timer.setSingleShot(True)
        self._ab_search_timer.setInterval(150)
        self._ab_search_timer.timeout.connect(self._refresh_abilities)

        self._nature_search_timer = QTimer(self)
        self._nature_search_timer.setSingleShot(True)
        self._nature_search_timer.setInterval(150)
        self._nature_search_timer.timeout.connect(self._refresh_natures)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        panel = QFrame()
        panel.setProperty("surface", "panel")
        self._panel_lay = QVBoxLayout(panel)
        self._panel_lay.setContentsMargins(16, 14, 16, 14)
        self._panel_lay.setSpacing(10)

        self._header_lbl = QLabel("")
        self._header_lbl.setProperty("role", "pageTitle")
        self._panel_lay.addWidget(self._header_lbl)

        # Exact 4-tab order: Moves -> Items -> Abilities -> Natures
        self._tabs = QTabWidget()
        self._tabs.addTab(self._build_moves_tab(), tr("tab_move_dex"))
        self._tabs.addTab(self._build_items_tab(), tr("tab_item_dex"))
        self._tabs.addTab(self._build_abilities_tab(), tr("tab_ability_dex"))
        self._tabs.addTab(self._build_natures_tab(), tr("tab_natures"))
        self._panel_lay.addWidget(self._tabs, stretch=1)

        root.addWidget(panel, stretch=1)

        self._ctrl.game_changed.connect(self._on_game_changed)
        self._ctrl.language_changed.connect(self.retranslate_ui)
        self._reload_all()

    # ------------------------------------------------------------------
    # Tab 1: Move Dex
    # ------------------------------------------------------------------

    def _build_moves_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(8)

        self._move_filters_grid = QGridLayout()
        self._move_filters_grid.setContentsMargins(0, 0, 0, 0)
        self._move_filters_grid.setHorizontalSpacing(8)
        self._move_filters_grid.setVerticalSpacing(6)

        self._move_search = QLineEdit()
        self._move_search.setClearButtonEnabled(True)
        self._move_search.setPlaceholderText(tr("search_move_placeholder"))
        self._move_search.textChanged.connect(lambda _t: self._move_search_timer.start())

        self._move_type_combo = QComboBox()
        self._move_type_combo.currentIndexChanged.connect(self._refresh_moves)

        self._move_cat_combo = QComboBox()
        self._populate_move_category_combo()
        self._move_cat_combo.currentIndexChanged.connect(self._refresh_moves)

        self._layout_move_filters(compact=False)
        lay.addLayout(self._move_filters_grid)

        self._moves_table = QTableWidget(0, 7)
        self._moves_table.setHorizontalHeaderLabels(
            [
                tr("col_move"),
                tr("col_type"),
                tr("col_category_full"),
                tr("col_power_full"),
                tr("col_accuracy_full"),
                tr("col_pp"),
                tr("col_effect_prio"),
            ]
        )
        self._moves_table.verticalHeader().setVisible(False)
        self._moves_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._moves_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._moves_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self._moves_table.setAlternatingRowColors(True)
        mh = self._moves_table.horizontalHeader()
        mh.setSectionResizeMode(0, QHeaderView.Stretch)
        for col in range(1, 7):
            mh.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self._moves_table.itemSelectionChanged.connect(self._on_move_selected)
        lay.addWidget(self._moves_table, stretch=1)

        detail_card = QFrame()
        detail_card.setProperty("surface", "card")
        dl = QVBoxLayout(detail_card)
        dl.setContentsMargins(12, 8, 12, 8)
        dl.setSpacing(4)

        self._move_title_lbl = QLabel("")
        self._move_title_lbl.setWordWrap(True)
        self._move_title_lbl.setVisible(False)

        self._move_effect_lbl = QLabel(tr("move_select_hint"))
        self._move_effect_lbl.setWordWrap(True)
        self._move_desc_lbl = self._move_effect_lbl  # Backward-compatible attribute alias

        self._move_flavor_lbl = QLabel("")
        self._move_flavor_lbl.setWordWrap(True)
        self._move_flavor_lbl.setProperty("role", "muted")
        self._move_flavor_lbl.setVisible(False)

        self._move_learners_lbl = QLabel("")
        self._move_learners_lbl.setWordWrap(True)
        self._move_learners_lbl.setProperty("role", "muted")

        dl.addWidget(self._move_title_lbl)
        dl.addWidget(self._move_effect_lbl)
        dl.addWidget(self._move_flavor_lbl)
        dl.addWidget(self._move_learners_lbl)
        lay.addWidget(detail_card)
        return w

    def _populate_move_category_combo(self) -> None:
        cur = self._move_cat_combo.currentData() or "all"
        self._move_cat_combo.blockSignals(True)
        self._move_cat_combo.clear()
        self._move_cat_combo.addItem(tr("cat_all"), "all")
        self._move_cat_combo.addItem(tr("cat_physical"), "physical")
        self._move_cat_combo.addItem(tr("cat_special"), "special")
        self._move_cat_combo.addItem(tr("cat_status"), "status")
        idx = self._move_cat_combo.findData(cur)
        self._move_cat_combo.setCurrentIndex(max(0, idx))
        self._move_cat_combo.blockSignals(False)

    def _layout_move_filters(self, compact: bool) -> None:
        while self._move_filters_grid.count():
            self._move_filters_grid.takeAt(0)
        for c in range(3):
            self._move_filters_grid.setColumnStretch(c, 0)
        if compact:
            self._move_filters_grid.addWidget(self._move_search, 0, 0, 1, 2)
            self._move_filters_grid.addWidget(self._move_type_combo, 1, 0)
            self._move_filters_grid.addWidget(self._move_cat_combo, 1, 1)
            self._move_filters_grid.setColumnStretch(0, 1)
            self._move_filters_grid.setColumnStretch(1, 1)
        else:
            self._move_filters_grid.addWidget(self._move_search, 0, 0)
            self._move_filters_grid.addWidget(self._move_type_combo, 0, 1)
            self._move_filters_grid.addWidget(self._move_cat_combo, 0, 2)
            self._move_filters_grid.setColumnStretch(0, 2)
            self._move_filters_grid.setColumnStretch(1, 1)
            self._move_filters_grid.setColumnStretch(2, 1)

    # ------------------------------------------------------------------
    # Tab 2: Item Dex
    # ------------------------------------------------------------------

    def _build_items_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(8)

        self._item_filters_grid = QGridLayout()
        self._item_filters_grid.setContentsMargins(0, 0, 0, 0)
        self._item_filters_grid.setHorizontalSpacing(8)
        self._item_filters_grid.setVerticalSpacing(6)

        self._item_search = QLineEdit()
        self._item_search.setClearButtonEnabled(True)
        self._item_search.setPlaceholderText(tr("search_item_placeholder"))
        self._item_search.textChanged.connect(lambda _t: self._item_search_timer.start())

        self._item_cat_combo = QComboBox()
        self._populate_item_category_combo()
        self._item_cat_combo.currentIndexChanged.connect(self._refresh_items)

        self._layout_item_filters(compact=False)
        lay.addLayout(self._item_filters_grid)

        self._items_table = QTableWidget(0, 3)
        self._items_table.setHorizontalHeaderLabels(
            [tr("col_item"), tr("col_category_full"), tr("col_effect")]
        )
        self._items_table.verticalHeader().setVisible(False)
        self._items_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._items_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._items_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self._items_table.setAlternatingRowColors(True)
        ih = self._items_table.horizontalHeader()
        ih.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        ih.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        ih.setSectionResizeMode(2, QHeaderView.Stretch)
        self._items_table.itemSelectionChanged.connect(self._on_item_selected)
        lay.addWidget(self._items_table, stretch=1)

        detail_card = QFrame()
        detail_card.setProperty("surface", "card")
        dl = QVBoxLayout(detail_card)
        dl.setContentsMargins(12, 8, 12, 8)
        dl.setSpacing(4)

        self._item_title_lbl = QLabel("")
        self._item_title_lbl.setWordWrap(True)
        self._item_title_lbl.setVisible(False)

        self._item_effect_lbl = QLabel(tr("item_select_hint"))
        self._item_effect_lbl.setWordWrap(True)

        self._item_flavor_lbl = QLabel("")
        self._item_flavor_lbl.setWordWrap(True)
        self._item_flavor_lbl.setProperty("role", "muted")
        self._item_flavor_lbl.setVisible(False)

        dl.addWidget(self._item_title_lbl)
        dl.addWidget(self._item_effect_lbl)
        dl.addWidget(self._item_flavor_lbl)
        lay.addWidget(detail_card)
        return w

    def _populate_item_category_combo(self) -> None:
        cur = self._item_cat_combo.currentData() or "all"
        self._item_cat_combo.blockSignals(True)
        self._item_cat_combo.clear()
        for cat_key in _ITEM_CATEGORY_KEYS:
            label = tr("item_category_all") if cat_key == "all" else localize_item_category(cat_key)
            self._item_cat_combo.addItem(label, cat_key)
        idx = self._item_cat_combo.findData(cur)
        self._item_cat_combo.setCurrentIndex(max(0, idx))
        self._item_cat_combo.blockSignals(False)

    def _layout_item_filters(self, compact: bool) -> None:
        while self._item_filters_grid.count():
            self._item_filters_grid.takeAt(0)
        for c in range(2):
            self._item_filters_grid.setColumnStretch(c, 0)
        if compact:
            self._item_filters_grid.addWidget(self._item_search, 0, 0)
            self._item_filters_grid.addWidget(self._item_cat_combo, 1, 0)
            self._item_filters_grid.setColumnStretch(0, 1)
        else:
            self._item_filters_grid.addWidget(self._item_search, 0, 0)
            self._item_filters_grid.addWidget(self._item_cat_combo, 0, 1)
            self._item_filters_grid.setColumnStretch(0, 2)
            self._item_filters_grid.setColumnStretch(1, 1)

    # ------------------------------------------------------------------
    # Tab 3: Ability Dex
    # ------------------------------------------------------------------

    def _build_abilities_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(8)

        self._ab_search = QLineEdit()
        self._ab_search.setClearButtonEnabled(True)
        self._ab_search.setPlaceholderText(tr("search_ability_placeholder"))
        self._ab_search.textChanged.connect(lambda _t: self._ab_search_timer.start())
        lay.addWidget(self._ab_search)

        self._ab_gen12_banner = QFrame()
        self._ab_gen12_banner.setProperty("surface", "alertWarn")
        bl = QVBoxLayout(self._ab_gen12_banner)
        bl.setContentsMargins(10, 6, 10, 6)
        self._ab_gen12_lbl = QLabel(tr("abilities_gen12_notice"))
        self._ab_gen12_lbl.setWordWrap(True)
        bl.addWidget(self._ab_gen12_lbl)
        self._ab_gen12_banner.setVisible(False)
        lay.addWidget(self._ab_gen12_banner)

        self._ab_table = QTableWidget(0, 2)
        self._ab_table.setHorizontalHeaderLabels([tr("col_ability"), tr("col_effect")])
        self._ab_table.verticalHeader().setVisible(False)
        self._ab_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._ab_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._ab_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self._ab_table.setAlternatingRowColors(True)
        ah = self._ab_table.horizontalHeader()
        ah.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        ah.setSectionResizeMode(1, QHeaderView.Stretch)
        self._ab_table.itemSelectionChanged.connect(self._on_ability_selected)
        lay.addWidget(self._ab_table, stretch=1)

        detail_card = QFrame()
        detail_card.setProperty("surface", "card")
        dl = QVBoxLayout(detail_card)
        dl.setContentsMargins(12, 8, 12, 8)
        dl.setSpacing(4)

        self._ab_title_lbl = QLabel("")
        self._ab_title_lbl.setWordWrap(True)
        self._ab_title_lbl.setVisible(False)

        self._ab_effect_lbl = QLabel("")
        self._ab_effect_lbl.setWordWrap(True)
        self._ab_effect_lbl.setVisible(False)

        self._ab_flavor_lbl = QLabel("")
        self._ab_flavor_lbl.setWordWrap(True)
        self._ab_flavor_lbl.setProperty("role", "muted")
        self._ab_flavor_lbl.setVisible(False)

        self._ab_holders_lbl = QLabel(tr("ability_select_hint"))
        self._ab_holders_lbl.setWordWrap(True)
        self._ab_holders_lbl.setProperty("role", "muted")

        dl.addWidget(self._ab_title_lbl)
        dl.addWidget(self._ab_effect_lbl)
        dl.addWidget(self._ab_flavor_lbl)
        dl.addWidget(self._ab_holders_lbl)
        lay.addWidget(detail_card)
        return w

    # ------------------------------------------------------------------
    # Tab 4: Natures Table
    # ------------------------------------------------------------------

    def _build_natures_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(8)

        self._nature_filters_grid = QGridLayout()
        self._nature_filters_grid.setContentsMargins(0, 0, 0, 0)
        self._nature_filters_grid.setHorizontalSpacing(8)
        self._nature_filters_grid.setVerticalSpacing(6)

        self._nature_search = QLineEdit()
        self._nature_search.setClearButtonEnabled(True)
        self._nature_search.setPlaceholderText(tr("search_nature_placeholder"))
        self._nature_search.textChanged.connect(lambda _t: self._nature_search_timer.start())

        self._nature_up_combo = QComboBox()
        self._nature_down_combo = QComboBox()
        self._populate_nature_stat_combos()
        self._nature_up_combo.currentIndexChanged.connect(self._refresh_natures)
        self._nature_down_combo.currentIndexChanged.connect(self._refresh_natures)

        self._nature_neutral_chk = QCheckBox(tr("nature_filter_neutral_only"))
        self._nature_neutral_chk.toggled.connect(self._on_nature_neutral_toggled)

        self._layout_nature_filters(compact=False)
        lay.addLayout(self._nature_filters_grid)

        self._natures_table = QTableWidget(0, 4)
        self._natures_table.setHorizontalHeaderLabels(
            [tr("col_nature"), tr("col_en_showdown"), tr("col_stat_up"), tr("col_stat_down")]
        )
        self._natures_table.verticalHeader().setVisible(False)
        self._natures_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._natures_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._natures_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self._natures_table.setAlternatingRowColors(True)
        nh = self._natures_table.horizontalHeader()
        for col in range(4):
            nh.setSectionResizeMode(col, QHeaderView.Stretch)
        lay.addWidget(self._natures_table, stretch=1)
        return w

    def _populate_nature_stat_combos(self) -> None:
        cur_up = self._nature_up_combo.currentData()
        cur_down = self._nature_down_combo.currentData()

        self._nature_up_combo.blockSignals(True)
        self._nature_up_combo.clear()
        self._nature_up_combo.addItem(tr("nature_filter_up"), None)
        for stat in _NATURE_STAT_KEYS:
            self._nature_up_combo.addItem(f"+10% {localize_stat_name_full(stat)}", stat)
        idx_up = self._nature_up_combo.findData(cur_up)
        self._nature_up_combo.setCurrentIndex(max(0, idx_up))
        self._nature_up_combo.blockSignals(False)

        self._nature_down_combo.blockSignals(True)
        self._nature_down_combo.clear()
        self._nature_down_combo.addItem(tr("nature_filter_down"), None)
        for stat in _NATURE_STAT_KEYS:
            self._nature_down_combo.addItem(f"−10% {localize_stat_name_full(stat)}", stat)
        idx_down = self._nature_down_combo.findData(cur_down)
        self._nature_down_combo.setCurrentIndex(max(0, idx_down))
        self._nature_down_combo.blockSignals(False)

    def _layout_nature_filters(self, compact: bool) -> None:
        while self._nature_filters_grid.count():
            self._nature_filters_grid.takeAt(0)
        for c in range(4):
            self._nature_filters_grid.setColumnStretch(c, 0)
        if compact:
            self._nature_filters_grid.addWidget(self._nature_search, 0, 0)
            self._nature_filters_grid.addWidget(self._nature_neutral_chk, 0, 1)
            self._nature_filters_grid.addWidget(self._nature_up_combo, 1, 0)
            self._nature_filters_grid.addWidget(self._nature_down_combo, 1, 1)
            self._nature_filters_grid.setColumnStretch(0, 1)
            self._nature_filters_grid.setColumnStretch(1, 1)
        else:
            self._nature_filters_grid.addWidget(self._nature_search, 0, 0)
            self._nature_filters_grid.addWidget(self._nature_up_combo, 0, 1)
            self._nature_filters_grid.addWidget(self._nature_down_combo, 0, 2)
            self._nature_filters_grid.addWidget(self._nature_neutral_chk, 0, 3)
            self._nature_filters_grid.setColumnStretch(0, 2)
            self._nature_filters_grid.setColumnStretch(1, 1)
            self._nature_filters_grid.setColumnStretch(2, 1)

    def _on_nature_neutral_toggled(self, checked: bool) -> None:
        self._nature_up_combo.setEnabled(not checked)
        self._nature_down_combo.setEnabled(not checked)
        self._refresh_natures()

    # ------------------------------------------------------------------
    # Responsive Mode & Internationalization
    # ------------------------------------------------------------------

    def set_compact_mode(self, compact: bool) -> None:
        """Adapt filter grids and padding for narrow tiling-WM / split-screen viewports."""
        self._compact_mode = bool(compact)
        if compact:
            self._panel_lay.setContentsMargins(10, 8, 10, 8)
            self._panel_lay.setSpacing(6)
        else:
            self._panel_lay.setContentsMargins(16, 14, 16, 14)
            self._panel_lay.setSpacing(10)
        self._layout_move_filters(compact)
        self._layout_item_filters(compact)
        self._layout_nature_filters(compact)

    def _on_game_changed(self, _game: GameContext) -> None:
        self._reload_all()

    def retranslate_ui(self, _lang: str = "") -> None:
        self._tabs.setTabText(0, tr("tab_move_dex"))
        self._tabs.setTabText(1, tr("tab_item_dex"))
        self._tabs.setTabText(2, tr("tab_ability_dex"))
        self._tabs.setTabText(3, tr("tab_natures"))

        self._move_search.setPlaceholderText(tr("search_move_placeholder"))
        self._item_search.setPlaceholderText(tr("search_item_placeholder"))
        self._ab_search.setPlaceholderText(tr("search_ability_placeholder"))
        self._nature_search.setPlaceholderText(tr("search_nature_placeholder"))

        self._populate_move_category_combo()
        self._populate_item_category_combo()
        self._populate_nature_stat_combos()
        self._nature_neutral_chk.setText(tr("nature_filter_neutral_only"))
        self._ab_gen12_lbl.setText(tr("abilities_gen12_notice"))

        self._moves_table.setHorizontalHeaderLabels(
            [
                tr("col_move"),
                tr("col_type"),
                tr("col_category_full"),
                tr("col_power_full"),
                tr("col_accuracy_full"),
                tr("col_pp"),
                tr("col_effect_prio"),
            ]
        )
        self._items_table.setHorizontalHeaderLabels(
            [tr("col_item"), tr("col_category_full"), tr("col_effect")]
        )
        self._ab_table.setHorizontalHeaderLabels([tr("col_ability"), tr("col_effect")])
        self._natures_table.setHorizontalHeaderLabels(
            [tr("col_nature"), tr("col_en_showdown"), tr("col_stat_up"), tr("col_stat_down")]
        )

        self._reset_move_detail()
        self._reset_item_detail()
        self._reset_ability_detail()
        self._reload_all()

    def _reset_move_detail(self) -> None:
        self._move_title_lbl.setVisible(False)
        self._move_title_lbl.setText("")
        self._move_effect_lbl.setText(tr("move_select_hint"))
        self._move_flavor_lbl.setVisible(False)
        self._move_flavor_lbl.setText("")
        self._move_learners_lbl.setText("")

    def _reset_item_detail(self) -> None:
        self._item_title_lbl.setVisible(False)
        self._item_title_lbl.setText("")
        self._item_effect_lbl.setText(tr("item_select_hint"))
        self._item_flavor_lbl.setVisible(False)
        self._item_flavor_lbl.setText("")

    def _reset_ability_detail(self) -> None:
        self._ab_title_lbl.setVisible(False)
        self._ab_title_lbl.setText("")
        self._ab_effect_lbl.setVisible(False)
        self._ab_effect_lbl.setText("")
        self._ab_flavor_lbl.setVisible(False)
        self._ab_flavor_lbl.setText("")
        self._ab_holders_lbl.setText(tr("ability_select_hint"))

    # ------------------------------------------------------------------
    # Data Reload & Refresh Handlers
    # ------------------------------------------------------------------

    def _reload_all(self) -> None:
        game = self._ctrl.active_game
        self._header_lbl.setText(
            tr("encyclopedia_title", short_name=game.short_name, roman=game.roman_generation)
        )

        self._move_type_combo.blockSignals(True)
        cur_type = self._move_type_combo.currentData()
        self._move_type_combo.clear()
        self._move_type_combo.addItem(tr("filter_type1_all"), None)
        for t in self._ctrl.repo.list_types(game.generation_id):
            self._move_type_combo.addItem(t.name, t.id)
        if cur_type is not None:
            idx = self._move_type_combo.findData(cur_type)
            if idx >= 0:
                self._move_type_combo.setCurrentIndex(idx)
        self._move_type_combo.blockSignals(False)

        self._refresh_moves()
        self._refresh_items()
        self._refresh_abilities()
        self._refresh_natures()

    def _refresh_moves(self) -> None:
        game = self._ctrl.active_game
        self._moves = self._ctrl.repo.list_moves(
            game.generation_id,
            search=self._move_search.text(),
            type_id=self._move_type_combo.currentData(),
            category=self._move_cat_combo.currentData() or "all",
        )
        self._moves_table.setUpdatesEnabled(False)
        self._moves_table.setRowCount(len(self._moves))
        for r, mv in enumerate(self._moves):
            n_it = QTableWidgetItem(mv.name)
            n_it.setData(Qt.UserRole, mv)
            t_it = QTableWidgetItem(mv.type_info.name)
            t_it.setForeground(QColor(mv.type_info.color_hex))

            ep_it = QTableWidgetItem(_format_effect_prio(mv.effect_chance, mv.priority))
            if mv.priority > 0:
                ep_it.setForeground(QColor("#4ade80"))
            elif mv.priority < 0:
                ep_it.setForeground(QColor("#f87171"))

            self._moves_table.setItem(r, 0, n_it)
            self._moves_table.setItem(r, 1, t_it)
            self._moves_table.setItem(r, 2, QTableWidgetItem(mv.category_es))
            self._moves_table.setItem(r, 3, QTableWidgetItem(str(mv.power) if mv.power else "—"))
            self._moves_table.setItem(r, 4, QTableWidgetItem(f"{mv.accuracy}%" if mv.accuracy else "—"))
            self._moves_table.setItem(r, 5, QTableWidgetItem(str(mv.pp) if mv.pp else "—"))
            self._moves_table.setItem(r, 6, ep_it)
        self._moves_table.setUpdatesEnabled(True)

    def _on_move_selected(self) -> None:
        rows = self._moves_table.selectionModel().selectedRows()
        if not rows:
            return
        item0 = self._moves_table.item(rows[0].row(), 0)
        mv: MoveInfo | None = item0.data(Qt.UserRole) if item0 is not None else None
        if mv is None:
            return

        meta_parts = [
            mv.type_info.name,
            mv.category_es,
            f"{tr('col_power_full')}: {mv.power if mv.power else '—'}",
            f"{tr('col_accuracy_full')}: {f'{mv.accuracy}%' if mv.accuracy else '—'}",
            f"{tr('col_pp')}: {mv.pp if mv.pp else '—'}",
        ]
        if mv.priority != 0:
            meta_parts.append(tr("priority_label", prio=f"{mv.priority:+d}"))
        if mv.effect_chance is not None and mv.effect_chance > 0:
            meta_parts.append(tr("effect_chance_label", chance=mv.effect_chance))

        self._move_title_lbl.setText(
            f"<b>{escape(mv.name)}</b> ({escape(mv.name_en)}) · {escape(' · '.join(meta_parts))}"
        )
        self._move_title_lbl.setVisible(True)

        primary = mv.primary_effect.strip() or tr("no_description_short")
        self._move_effect_lbl.setText(f"<b>{escape(tr('move_effect_label'))}:</b> {escape(primary)}")

        desc_clean = mv.description.strip()
        effect_clean = mv.effect_text.strip()
        if desc_clean and effect_clean and desc_clean != effect_clean:
            self._move_flavor_lbl.setText(f"{tr('move_flavor_label')}: {desc_clean}")
            self._move_flavor_lbl.setVisible(True)
        else:
            self._move_flavor_lbl.setVisible(False)
            self._move_flavor_lbl.setText("")

        learners = self._ctrl.repo.get_pokemon_learning_move(mv.id, self._ctrl.active_game.id)
        if learners:
            preview = ", ".join(m.display_name for m in learners[:18])
            extra = tr("more_suffix", n=len(learners) - 18) if len(learners) > 18 else ""
            self._move_learners_lbl.setText(
                tr("learned_by", short_name=self._ctrl.active_game.short_name, preview=preview, extra=extra)
            )
        else:
            self._move_learners_lbl.setText(
                tr("no_learners", short_name=self._ctrl.active_game.short_name)
            )

    def _refresh_items(self) -> None:
        game = self._ctrl.active_game
        self._items = self._ctrl.repo.list_items(
            game.generation_id,
            search=self._item_search.text(),
            category_key=self._item_cat_combo.currentData() or "all",
        )
        self._items_table.setUpdatesEnabled(False)
        self._items_table.setRowCount(len(self._items))
        for r, it in enumerate(self._items):
            n_it = QTableWidgetItem(it.name)
            n_it.setData(Qt.UserRole, it)
            cat_it = QTableWidgetItem(localize_item_category(it.category_key))
            ef_it = QTableWidgetItem(it.primary_effect or tr("no_description_short"))
            self._items_table.setItem(r, 0, n_it)
            self._items_table.setItem(r, 1, cat_it)
            self._items_table.setItem(r, 2, ef_it)
        self._items_table.setUpdatesEnabled(True)

        if not self._items:
            self._item_title_lbl.setVisible(False)
            self._item_flavor_lbl.setVisible(False)
            self._item_effect_lbl.setText(tr("no_items_found"))
        elif not self._items_table.selectionModel().selectedRows():
            self._reset_item_detail()

    def _on_item_selected(self) -> None:
        rows = self._items_table.selectionModel().selectedRows()
        if not rows:
            return
        item0 = self._items_table.item(rows[0].row(), 0)
        it: ItemInfo | None = item0.data(Qt.UserRole) if item0 is not None else None
        if it is None:
            return

        roman = _ROMAN_GEN.get(it.debut_generation_id, str(it.debut_generation_id))
        meta_parts = [
            f"{tr('item_meta_category')}: {localize_item_category(it.category_key)}",
            f"{tr('item_meta_debut')}: {tr('item_gen_label', roman=roman)}",
        ]
        if it.fling_power is not None and it.fling_power > 0:
            meta_parts.append(f"{tr('item_meta_fling')}: {it.fling_power}")
        if it.cost > 0:
            meta_parts.append(f"{tr('item_meta_cost')}: {it.cost} ₽")

        self._item_title_lbl.setText(
            f"<b>{escape(it.name)}</b> ({escape(it.name_en)}) · {escape(' · '.join(meta_parts))}"
        )
        self._item_title_lbl.setVisible(True)

        primary = it.primary_effect.strip() or tr("no_description_short")
        self._item_effect_lbl.setText(primary)

        desc_clean = it.description.strip()
        effect_clean = it.effect_text.strip()
        if desc_clean and effect_clean and desc_clean != effect_clean:
            self._item_flavor_lbl.setText(f"{tr('move_flavor_label')}: {desc_clean}")
            self._item_flavor_lbl.setVisible(True)
        else:
            self._item_flavor_lbl.setVisible(False)
            self._item_flavor_lbl.setText("")

    def _refresh_abilities(self) -> None:
        game = self._ctrl.active_game
        is_gen12 = game.generation_id < 3
        self._ab_gen12_banner.setVisible(is_gen12)
        query_gen = 9 if is_gen12 else game.generation_id

        self._abilities = self._ctrl.repo.list_abilities(
            query_gen,
            search=self._ab_search.text(),
        )
        self._ab_table.setUpdatesEnabled(False)
        self._ab_table.setRowCount(len(self._abilities))
        for r, ab in enumerate(self._abilities):
            n_it = QTableWidgetItem(ab.name)
            n_it.setData(Qt.UserRole, ab)
            self._ab_table.setItem(r, 0, n_it)
            self._ab_table.setItem(r, 1, QTableWidgetItem(ab.primary_effect or tr("no_description_short")))
        self._ab_table.setUpdatesEnabled(True)

    def _on_ability_selected(self) -> None:
        rows = self._ab_table.selectionModel().selectedRows()
        if not rows:
            return
        item0 = self._ab_table.item(rows[0].row(), 0)
        ab: AbilityInfo | None = item0.data(Qt.UserRole) if item0 is not None else None
        if ab is None:
            return

        self._ab_title_lbl.setText(f"<b>{escape(ab.name)}</b> ({escape(ab.name_en)})")
        self._ab_title_lbl.setVisible(True)

        primary = ab.primary_effect.strip() or tr("no_description_short")
        self._ab_effect_lbl.setText(primary)
        self._ab_effect_lbl.setVisible(True)

        desc_clean = ab.description.strip()
        effect_clean = ab.effect_text.strip()
        if desc_clean and effect_clean and desc_clean != effect_clean:
            self._ab_flavor_lbl.setText(f"{tr('move_flavor_label')}: {desc_clean}")
            self._ab_flavor_lbl.setVisible(True)
        else:
            self._ab_flavor_lbl.setVisible(False)
            self._ab_flavor_lbl.setText("")

        holders = self._ctrl.repo.get_pokemon_with_ability(ab.id, self._ctrl.active_game.id)
        if not self._ctrl.active_game.has_abilities:
            self._ab_holders_lbl.setText(
                tr("abilities_inactive_in", short_name=self._ctrl.active_game.short_name)
            )
        elif holders:
            preview = ", ".join(m.display_name for m in holders[:20])
            extra = tr("more_suffix", n=len(holders) - 20) if len(holders) > 20 else ""
            self._ab_holders_lbl.setText(
                tr("species_with_ability", name=ab.name, preview=preview, extra=extra)
            )
        else:
            self._ab_holders_lbl.setText(
                tr("no_ability_holders", name=ab.name, short_name=self._ctrl.active_game.short_name)
            )

    def _refresh_natures(self) -> None:
        neutral_only = self._nature_neutral_chk.isChecked()
        natures = self._ctrl.repo.list_natures(
            search=self._nature_search.text(),
            increased_stat=None if neutral_only else self._nature_up_combo.currentData(),
            decreased_stat=None if neutral_only else self._nature_down_combo.currentData(),
            neutral_only=neutral_only,
        )
        self._natures_table.setUpdatesEnabled(False)
        self._natures_table.setRowCount(len(natures))
        for r, nat in enumerate(natures):
            self._natures_table.setItem(r, 0, QTableWidgetItem(nat.name))
            self._natures_table.setItem(r, 1, QTableWidgetItem(nat.name_en))
            inc_it = QTableWidgetItem(localize_stat_name_full(nat.increased_stat or ""))
            dec_it = QTableWidgetItem(localize_stat_name_full(nat.decreased_stat or ""))
            if not nat.is_neutral:
                inc_it.setForeground(QColor("#4ade80"))
                dec_it.setForeground(QColor("#f87171"))
            else:
                inc_it.setForeground(QColor("#9ca3af"))
                dec_it.setForeground(QColor("#9ca3af"))
            self._natures_table.setItem(r, 2, inc_it)
            self._natures_table.setItem(r, 3, dec_it)
        self._natures_table.setUpdatesEnabled(True)
