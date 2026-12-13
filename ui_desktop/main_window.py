"""KuroDex Desktop Main Window and Entry Point (PySide6 / Qt6 — Windows & Linux)."""

from __future__ import annotations

import os
import sys

from ui_desktop.qt_compat import QSize, Qt, QTimer
from ui_desktop.qt_compat import QColor, QIcon, QKeySequence, QPainter, QPainterPath, QPalette, QPixmap, QShortcut
from ui_desktop.qt_compat import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from core.i18n import tr
from core.models import GameContext
from ui_desktop.app_state import AppController, get_resource_path
from ui_desktop.views import (
    BackupView,
    CompareView,
    EncyclopediaView,
    HelpView,
    PokedexView,
    TeamView,
    TrackerView,
)
from ui_desktop.widgets.controls import SearchableComboBox
from ui_desktop.widgets.icons import make_svg_icon

COMPACT_WIDTH_THRESHOLD = 1080


class MainWindow(QMainWindow):
    """Main KuroDex window: Left Rail + Top Context/Filter Bar + Stacked Views + Tiling-WM Adaptive Mode."""

    def __init__(self, controller: AppController) -> None:
        super().__init__()
        self._ctrl = controller
        self._compact_mode: bool | None = None

        self.setWindowTitle("KuroDex")
        self.resize(1380, 840)
        self.setMinimumSize(620, 540)

        icon_path = get_resource_path("ui_desktop/assets/kurodex_icon.png")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        central = QWidget()
        central.setObjectName("centralRoot")
        self.setCentralWidget(central)

        root_lay = QHBoxLayout(central)
        root_lay.setContentsMargins(0, 0, 0, 0)
        root_lay.setSpacing(0)

        # 1. Left Navigation Rail (92px wide; compacts to 60px in split-screen WM)
        self._brand_lbl: QLabel | None = None
        self._rail = self._build_left_rail()
        root_lay.addWidget(self._rail)

        # 2. Right Workspace Column
        workspace = QWidget()
        self._ws_lay = QVBoxLayout(workspace)
        self._ws_lay.setContentsMargins(14, 12, 14, 12)
        self._ws_lay.setSpacing(10)

        # Top Bar (adaptive 1-row wide / 2-row compact)
        self._top_bar = self._build_top_bar()
        self._ws_lay.addWidget(self._top_bar)

        # Combinable Filter Row (adaptive 1-row wide / 2-row compact)
        self._filter_row = self._build_filter_row()
        self._ws_lay.addWidget(self._filter_row)

        # Stacked Modules (lazy-initialized for fast startup on low-end Windows & Linux!)
        self._stack = QStackedWidget()
        self._pokedex_view = PokedexView(self._ctrl)
        self._lazy_views: dict[int, QWidget] = {0: self._pokedex_view}
        self._stack.addWidget(self._pokedex_view)  # 0
        for _ in range(1, 7):
            self._stack.addWidget(QWidget())       # 1..6 lightweight placeholders until visited
        self._ws_lay.addWidget(self._stack, stretch=1)

        root_lay.addWidget(workspace, stretch=1)

        # 200ms Debounced Instant Search
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(200)
        self._search_timer.timeout.connect(self._apply_top_filters)

        # Owned toast auto-clear timer
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.setInterval(4500)
        self._toast_timer.timeout.connect(lambda: self._toast_lbl.setText(""))

        # Signal connections
        self._pokedex_view.quick_type_changed.connect(self._sync_type1_combo_from_quick_tab)
        self._pokedex_view.compact_detail_visibility_changed.connect(self._on_compact_detail_visibility)
        self._ctrl.game_changed.connect(self._on_game_changed)
        self._ctrl.language_changed.connect(self._on_language_changed)
        self._ctrl.status_message.connect(self._show_status_message)
        self._ctrl.compare_requested.connect(self._on_compare_requested)
        self._ctrl.add_to_team_requested.connect(self._on_lazy_add_to_team)
        self._ctrl.add_member_to_team_requested.connect(self._on_lazy_add_member_to_team)

        # Keyboard shortcuts
        self._setup_shortcuts()

        # Populate initial Generation context
        self._populate_game_selector()
        self._update_context_indicators(self._ctrl.active_game)
        self._populate_type_filters(self._ctrl.active_game.generation_id)
        self._nav_buttons[0].setChecked(True)
        self._switch_module(0)
        self._apply_responsive_mode(self.width() < COMPACT_WIDTH_THRESHOLD)

    def _ensure_module(self, idx: int) -> QWidget:
        existing = self._lazy_views.get(idx)
        if existing is not None:
            return existing
        if idx == 1:
            view: QWidget = CompareView(self._ctrl)
        elif idx == 2:
            view = TeamView(self._ctrl)
        elif idx == 3:
            view = EncyclopediaView(self._ctrl)
        elif idx == 4:
            view = TrackerView(self._ctrl)
        elif idx == 5:
            view = BackupView(self._ctrl)
        else:
            view = HelpView(self._ctrl)

        old_placeholder = self._stack.widget(idx)
        self._stack.removeWidget(old_placeholder)
        old_placeholder.deleteLater()
        self._stack.insertWidget(idx, view)
        self._lazy_views[idx] = view
        if hasattr(view, "set_compact_mode") and self._compact_mode is not None:
            view.set_compact_mode(bool(self._compact_mode))
        return view

    @property
    def _compare_view(self) -> CompareView:
        return self._ensure_module(1)  # type: ignore[return-value]

    @property
    def _team_view(self) -> TeamView:
        return self._ensure_module(2)  # type: ignore[return-value]

    @property
    def _encyclopedia_view(self) -> EncyclopediaView:
        return self._ensure_module(3)  # type: ignore[return-value]

    @property
    def _tracker_view(self) -> TrackerView:
        return self._ensure_module(4)  # type: ignore[return-value]

    @property
    def _backup_view(self) -> BackupView:
        return self._ensure_module(5)  # type: ignore[return-value]

    @property
    def _help_view(self) -> HelpView:
        return self._ensure_module(6)  # type: ignore[return-value]

    def _make_rounded_logo(self, size: int) -> QPixmap:
        icon_path = get_resource_path("ui_desktop/assets/kurodex_icon.png")
        return QPixmap(str(icon_path)).scaled(
            size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )

    def _build_left_rail(self) -> QFrame:
        rail = QFrame()
        rail.setObjectName("leftRail")
        rail.setFixedWidth(92)

        self._rail_lay = QVBoxLayout(rail)
        self._rail_lay.setContentsMargins(7, 10, 7, 12)
        self._rail_lay.setSpacing(6)

        icon_path = get_resource_path("ui_desktop/assets/kurodex_icon.png")
        if icon_path.exists():
            self._brand_lbl = QLabel()
            self._brand_lbl.setFixedSize(54, 54)
            self._brand_lbl.setAlignment(Qt.AlignCenter)
            self._brand_lbl.setToolTip("KuroDex")
            self._brand_lbl.setPixmap(self._make_rounded_logo(52))
            self._rail_lay.addWidget(self._brand_lbl, alignment=Qt.AlignCenter)
            self._rail_lay.addSpacing(4)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        self._nav_buttons: list[QToolButton] = []
        self._nav_labels: list[str] = []

        self._nav_keys = [
            "nav_pokedex",
            "nav_compare",
            "nav_team",
            "nav_encyclopedia",
            "nav_tracker",
            "nav_backup",
            "nav_help",
        ]
        main_specs = [
            (0, "pokedex", tr("nav_pokedex")),
            (1, "compare", tr("nav_compare")),
            (2, "team", tr("nav_team")),
            (3, "encyclopedia", tr("nav_encyclopedia")),
            (4, "tracker", tr("nav_tracker")),
        ]
        for idx, icon_name, label in main_specs:
            btn = self._make_rail_button(idx, icon_name, label)
            self._rail_lay.addWidget(btn)

        self._rail_lay.addStretch()

        # Quick Language Switcher Button (Auto / ES / PT-BR / EN)
        self._lang_btn = QToolButton()
        self._lang_btn.setProperty("railNav", True)
        self._lang_btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self._lang_btn.setIcon(make_svg_icon("globe", "#e5e7eb", 20))
        self._lang_btn.setIconSize(QSize(20, 20))
        self._lang_btn.setText(self._lang_button_label())
        self._lang_btn.setToolTip(tr("lang_dialog_title"))
        self._lang_btn.setFixedWidth(78)
        self._lang_btn.setMinimumHeight(50)
        self._lang_btn.setCursor(Qt.PointingHandCursor)
        self._lang_btn.clicked.connect(self._show_language_menu)
        self._rail_lay.addWidget(self._lang_btn)

        util_specs = [
            (5, "backup", tr("nav_backup")),
            (6, "help", tr("nav_help")),
        ]
        for idx, icon_name, label in util_specs:
            btn = self._make_rail_button(idx, icon_name, label)
            self._rail_lay.addWidget(btn)

        return rail

    def _lang_button_label(self) -> str:
        code = self._ctrl.active_language
        short = {"es": "ES", "pt_BR": "PT-BR", "en": "EN"}.get(code, "ES")
        return f"{tr('nav_language')}\n{short}"

    def _show_language_menu(self) -> None:
        menu = QMenu(self)
        cur_pref = self._ctrl.language_preference
        options = [
            ("auto", tr("lang_auto")),
            ("es", tr("lang_es")),
            ("pt_BR", tr("lang_pt_BR")),
            ("en", tr("lang_en")),
        ]
        for pref_key, label in options:
            act = menu.addAction(f"✓ {label}" if pref_key == cur_pref else f"   {label}")
            act.triggered.connect(lambda _c=False, p=pref_key: self._ctrl.set_language(p))
        pos = self._lang_btn.mapToGlobal(self._lang_btn.rect().topRight())
        menu.exec(pos)

    def _make_rail_button(self, idx: int, icon_name: str, label: str) -> QToolButton:
        btn = QToolButton()
        btn.setProperty("railNav", True)
        btn.setCheckable(True)
        btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        btn.setIcon(make_svg_icon(icon_name, "#e5e7eb", 22))
        btn.setIconSize(QSize(22, 22))
        btn.setText(label)
        btn.setToolTip(label.replace("\n", " "))
        btn.setFixedWidth(78)
        btn.setMinimumHeight(58)
        btn.setCursor(Qt.PointingHandCursor)
        btn.clicked.connect(lambda _c=False, i=idx: self._switch_module(i))
        self._nav_group.addButton(btn, idx)
        self._nav_buttons.append(btn)
        self._nav_labels.append(label)
        return btn

    def _build_top_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("topBar")
        self._top_grid = QGridLayout(bar)
        self._top_grid.setContentsMargins(0, 0, 0, 0)
        self._top_grid.setHorizontalSpacing(10)
        self._top_grid.setVerticalSpacing(6)

        self._game_combo = SearchableComboBox(tr("gen_filter_placeholder"))
        self._game_combo.setObjectName("gameSelector")
        self._game_combo.setMinimumWidth(220)
        self._game_combo.currentIndexChanged.connect(self._on_game_combo_changed)

        self._gen_badge = QLabel(tr("badge_global"))
        self._gen_badge.setProperty("role", "genBadge")
        self._gen_badge.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText(tr("search_placeholder"))
        self._search_input.setClearButtonEnabled(True)
        self._search_input.setMinimumWidth(180)
        self._search_input.textChanged.connect(lambda _t: self._search_timer.start())

        self._top_spacer = QWidget()
        self._top_spacer.setVisible(False)

        self._layout_top_bar(compact=False)
        return bar

    def _layout_top_bar(self, compact: bool) -> None:
        while self._top_grid.count():
            self._top_grid.takeAt(0)
        for c in range(4):
            self._top_grid.setColumnStretch(c, 0)

        if compact:
            self._game_combo.setMinimumWidth(160)
            self._top_grid.addWidget(self._game_combo, 0, 0)
            self._top_grid.addWidget(self._gen_badge, 0, 1)
            self._top_grid.addWidget(self._search_input, 1, 0, 1, 2)
            self._top_grid.setColumnStretch(0, 1)
        else:
            self._game_combo.setMinimumWidth(310)
            self._top_grid.addWidget(self._game_combo, 0, 0)
            self._top_grid.addWidget(self._gen_badge, 0, 1)
            self._top_grid.addWidget(self._search_input, 0, 2)
            self._top_grid.addWidget(self._top_spacer, 0, 3)
            self._top_grid.setColumnStretch(2, 1)
            self._top_grid.setColumnStretch(3, 1)

    def _build_filter_row(self) -> QFrame:
        row = QFrame()
        row.setObjectName("filterRow")
        self._filter_grid = QGridLayout(row)
        self._filter_grid.setContentsMargins(0, 0, 0, 0)
        self._filter_grid.setHorizontalSpacing(8)
        self._filter_grid.setVerticalSpacing(6)

        self._type1_combo = QComboBox()
        self._type1_combo.currentIndexChanged.connect(self._apply_top_filters)

        self._type2_combo = QComboBox()
        self._type2_combo.currentIndexChanged.connect(self._apply_top_filters)

        self._rarity_combo = QComboBox()
        self._rarity_combo.currentIndexChanged.connect(self._apply_top_filters)

        self._caught_combo = QComboBox()
        self._caught_combo.currentIndexChanged.connect(self._apply_top_filters)

        self._form_filter_combo = QComboBox()
        self._form_filter_combo.currentIndexChanged.connect(self._apply_top_filters)

        self._populate_static_filter_combos()

        self._clear_btn = QPushButton(tr("clear_filters"))
        self._clear_btn.setCursor(Qt.PointingHandCursor)
        self._clear_btn.clicked.connect(self._clear_filters)

        self._toast_lbl = QLabel("")
        self._toast_lbl.setProperty("role", "muted")

        self._layout_filter_row(compact=False)
        return row

    def _layout_filter_row(self, compact: bool) -> None:
        while self._filter_grid.count():
            self._filter_grid.takeAt(0)
        for c in range(7):
            self._filter_grid.setColumnStretch(c, 0)

        if compact:
            for cb in (
                self._type1_combo,
                self._type2_combo,
                self._rarity_combo,
                self._caught_combo,
                self._form_filter_combo,
            ):
                cb.setMinimumWidth(0)
            self._filter_grid.addWidget(self._type1_combo, 0, 0)
            self._filter_grid.addWidget(self._type2_combo, 0, 1)
            self._filter_grid.addWidget(self._rarity_combo, 0, 2)
            self._filter_grid.addWidget(self._form_filter_combo, 1, 0)
            self._filter_grid.addWidget(self._caught_combo, 1, 1)
            self._filter_grid.addWidget(self._clear_btn, 1, 2)
            self._filter_grid.addWidget(self._toast_lbl, 2, 0, 1, 3)
            for c in range(3):
                self._filter_grid.setColumnStretch(c, 1)
        else:
            self._type1_combo.setMinimumWidth(120)
            self._type2_combo.setMinimumWidth(120)
            self._rarity_combo.setMinimumWidth(125)
            self._form_filter_combo.setMinimumWidth(155)
            self._caught_combo.setMinimumWidth(135)
            self._filter_grid.addWidget(self._type1_combo, 0, 0)
            self._filter_grid.addWidget(self._type2_combo, 0, 1)
            self._filter_grid.addWidget(self._rarity_combo, 0, 2)
            self._filter_grid.addWidget(self._form_filter_combo, 0, 3)
            self._filter_grid.addWidget(self._caught_combo, 0, 4)
            self._filter_grid.addWidget(self._clear_btn, 0, 5)
            self._filter_grid.addWidget(self._toast_lbl, 0, 6)
            self._filter_grid.setColumnStretch(6, 1)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        is_compact = self.width() < COMPACT_WIDTH_THRESHOLD
        if is_compact != self._compact_mode:
            self._apply_responsive_mode(is_compact)

    def _apply_responsive_mode(self, compact: bool) -> None:
        self._compact_mode = compact

        # Left rail compaction when tiled side-by-side in a WM
        if compact:
            self._rail.setFixedWidth(60)
            self._rail_lay.setContentsMargins(5, 8, 5, 10)
            if self._brand_lbl is not None:
                self._brand_lbl.setFixedSize(42, 42)
                self._brand_lbl.setPixmap(self._make_rounded_logo(40))
            for btn in self._nav_buttons:
                btn.setToolButtonStyle(Qt.ToolButtonIconOnly)
                btn.setFixedWidth(48)
                btn.setMinimumHeight(44)
            self._lang_btn.setToolButtonStyle(Qt.ToolButtonIconOnly)
            self._lang_btn.setFixedWidth(48)
            self._lang_btn.setMinimumHeight(40)
            self._ws_lay.setContentsMargins(10, 8, 10, 8)
            self._ws_lay.setSpacing(8)
        else:
            self._rail.setFixedWidth(92)
            self._rail_lay.setContentsMargins(7, 10, 7, 12)
            if self._brand_lbl is not None:
                self._brand_lbl.setFixedSize(54, 54)
                self._brand_lbl.setPixmap(self._make_rounded_logo(52))
            for btn, label in zip(self._nav_buttons, self._nav_labels):
                btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
                btn.setText(label)
                btn.setFixedWidth(78)
                btn.setMinimumHeight(58)
            self._lang_btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            self._lang_btn.setText(self._lang_button_label())
            self._lang_btn.setFixedWidth(78)
            self._lang_btn.setMinimumHeight(50)
            self._ws_lay.setContentsMargins(14, 12, 14, 12)
            self._ws_lay.setSpacing(10)

        self._layout_top_bar(compact)
        self._layout_filter_row(compact)

        for view in self._lazy_views.values():
            if hasattr(view, "set_compact_mode"):
                view.set_compact_mode(compact)

    def _setup_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._focus_search)
        QShortcut(QKeySequence("S"), self, activated=self._shortcut_toggle_shiny)
        QShortcut(QKeySequence("C"), self, activated=self._shortcut_toggle_caught)
        QShortcut(QKeySequence("Escape"), self, activated=self._shortcut_escape)
        for num in range(1, 6):
            idx = num - 1
            QShortcut(QKeySequence(f"Ctrl+{num}"), self, activated=lambda i=idx: self._select_nav(i))

    def _shortcut_escape(self) -> None:
        if self._stack.currentIndex() == 0:
            self._pokedex_view.show_catalog_in_compact()
        elif self._stack.currentIndex() == 4:
            self._tracker_view.show_table_in_compact()

    def _on_compact_detail_visibility(self, detail_open: bool) -> None:
        if self._stack.currentIndex() == 0:
            show_filters = not (bool(self._compact_mode) and detail_open)
            self._filter_row.setVisible(show_filters)
            self._search_input.setVisible(show_filters)

    def _focus_search(self) -> None:
        if self._stack.currentIndex() != 0:
            self._select_nav(0)
        self._search_input.setFocus()
        self._search_input.selectAll()

    def _shortcut_toggle_shiny(self) -> None:
        if self._stack.currentIndex() == 0 and not isinstance(self.focusWidget(), QLineEdit):
            self._pokedex_view.detail_panel.toggle_shiny()

    def _shortcut_toggle_caught(self) -> None:
        if self._stack.currentIndex() == 0 and not isinstance(self.focusWidget(), QLineEdit):
            self._pokedex_view.detail_panel.toggle_caught_current()

    def _select_nav(self, idx: int) -> None:
        if 0 <= idx < len(self._nav_buttons):
            self._nav_buttons[idx].setChecked(True)
            self._switch_module(idx)

    def _switch_module(self, idx: int) -> None:
        self._ensure_module(idx)
        self._stack.setCurrentIndex(idx)
        self._filter_row.setVisible(idx == 0)
        self._search_input.setVisible(idx == 0)
        self._top_spacer.setVisible(idx != 0 and not bool(self._compact_mode))
        if idx == 4:
            self._tracker_view.refresh()

    def _populate_static_filter_combos(self) -> None:
        cur_rarity = self._rarity_combo.currentData() or "all"
        self._rarity_combo.blockSignals(True)
        self._rarity_combo.clear()
        for label_key, val in (
            ("filter_rarity_all", "all"),
            ("rarity_common", "common"),
            ("rarity_legendary", "legendary"),
            ("rarity_mythical", "mythical"),
            ("rarity_paradox", "paradox"),
        ):
            self._rarity_combo.addItem(tr(label_key), val)
        r_idx = self._rarity_combo.findData(cur_rarity)
        self._rarity_combo.setCurrentIndex(max(0, r_idx))
        self._rarity_combo.blockSignals(False)

        cur_caught = self._caught_combo.currentData() or "all"
        self._caught_combo.blockSignals(True)
        self._caught_combo.clear()
        for label_key, val in (
            ("filter_caught_all", "all"),
            ("filter_caught", "caught"),
            ("filter_missing", "missing"),
            ("filter_shiny", "shiny"),
        ):
            self._caught_combo.addItem(tr(label_key), val)
        c_idx = self._caught_combo.findData(cur_caught)
        self._caught_combo.setCurrentIndex(max(0, c_idx))
        self._caught_combo.blockSignals(False)

        cur_form = self._form_filter_combo.currentData() or "default"
        self._form_filter_combo.blockSignals(True)
        self._form_filter_combo.clear()
        for label_key, val in (
            ("filter_forms_default", "default"),
            ("filter_forms_all", "all"),
            ("filter_forms_regional", "regional"),
            ("filter_forms_mega", "mega"),
            ("filter_forms_gmax", "gmax"),
            ("filter_forms_special", "special"),
        ):
            self._form_filter_combo.addItem(tr(label_key), val)
        f_idx = self._form_filter_combo.findData(cur_form)
        self._form_filter_combo.setCurrentIndex(max(0, f_idx))
        self._form_filter_combo.blockSignals(False)

    def _on_language_changed(self, _lang: str) -> None:
        self._nav_labels = [tr(k) for k in self._nav_keys]
        for btn, label in zip(self._nav_buttons, self._nav_labels):
            btn.setToolTip(label.replace("\n", " "))
            if not bool(self._compact_mode):
                btn.setText(label)
        self._lang_btn.setToolTip(tr("lang_dialog_title"))
        if not bool(self._compact_mode):
            self._lang_btn.setText(self._lang_button_label())
        self._search_input.setPlaceholderText(tr("search_placeholder"))
        self._clear_btn.setText(tr("clear_filters"))
        self._populate_game_selector()
        self._update_context_indicators(self._ctrl.active_game)
        self._populate_type_filters(self._ctrl.active_game.generation_id)
        self._populate_static_filter_combos()

    def _populate_game_selector(self) -> None:
        self._game_combo.blockSignals(True)
        self._game_combo.clear()
        active_id = self._ctrl.active_game.id
        sel_idx = 0
        for idx, g in enumerate(self._ctrl.repo.list_generations(include_global=True)):
            self._game_combo.addItem(g.name, g.id)
            if g.id == active_id:
                sel_idx = idx
        self._game_combo.setCurrentIndex(sel_idx)
        self._game_combo.blockSignals(False)

    def _populate_type_filters(self, generation_id: int) -> None:
        types = self._ctrl.repo.list_types(generation_id)
        for combo, prefix in (
            (self._type1_combo, tr("filter_type1_all")),
            (self._type2_combo, tr("filter_type2_all")),
        ):
            prev_val = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            combo.addItem(prefix, None)
            for t in types:
                combo.addItem(t.name, t.id)
            idx = combo.findData(prev_val)
            combo.setCurrentIndex(max(0, idx))
            combo.blockSignals(False)

    def _update_context_indicators(self, game: GameContext) -> None:
        self._gen_badge.setText(tr("badge_global") if game.is_global_catalog else tr("badge_gen", roman=game.roman_generation))

    def _on_compare_requested(self, species_id: int, game_id: int) -> None:
        self._select_nav(1)
        self._compare_view.load_species_into_left(species_id, game_id)

    def _on_lazy_add_to_team(self, pokemon, ability) -> None:
        if 2 not in self._lazy_views:
            self._team_view.add_pokemon_to_next_slot(pokemon, ability)

    def _on_lazy_add_member_to_team(self, member) -> None:
        if 2 not in self._lazy_views:
            self._team_view.add_member_to_next_slot(member)

    def _on_game_combo_changed(self, idx: int) -> None:
        if idx < 0:
            return
        gid = self._game_combo.itemData(idx)
        if gid is not None:
            self._ctrl.set_game(int(gid))

    def _on_game_changed(self, game: GameContext) -> None:
        idx = self._game_combo.findData(game.id)
        if idx >= 0 and self._game_combo.currentIndex() != idx:
            self._game_combo.blockSignals(True)
            self._game_combo.setCurrentIndex(idx)
            self._game_combo.blockSignals(False)
        self._update_context_indicators(game)
        self._populate_type_filters(game.generation_id)
        self._search_input.blockSignals(True)
        self._search_input.clear()
        self._search_input.blockSignals(False)
        self._rarity_combo.setCurrentIndex(0)
        self._form_filter_combo.blockSignals(True)
        self._form_filter_combo.setCurrentIndex(0)
        self._form_filter_combo.blockSignals(False)
        self._caught_combo.setCurrentIndex(0)

    def _sync_type1_combo_from_quick_tab(self, type_id: int | None) -> None:
        self._type1_combo.blockSignals(True)
        idx = self._type1_combo.findData(type_id)
        self._type1_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self._type1_combo.blockSignals(False)

    def _apply_top_filters(self) -> None:
        self._pokedex_view.apply_filters(
            search=self._search_input.text(),
            type1_id=self._type1_combo.currentData(),
            type2_id=self._type2_combo.currentData(),
            rarity=self._rarity_combo.currentData() or "all",
            caught=self._caught_combo.currentData() or "all",
            form_filter=self._form_filter_combo.currentData() or "default",
        )

    def _clear_filters(self) -> None:
        self._search_input.blockSignals(True)
        self._search_input.clear()
        self._search_input.blockSignals(False)
        self._type1_combo.blockSignals(True)
        self._type1_combo.setCurrentIndex(0)
        self._type1_combo.blockSignals(False)
        self._type2_combo.blockSignals(True)
        self._type2_combo.setCurrentIndex(0)
        self._type2_combo.blockSignals(False)
        self._rarity_combo.blockSignals(True)
        self._rarity_combo.setCurrentIndex(0)
        self._rarity_combo.blockSignals(False)
        self._form_filter_combo.blockSignals(True)
        self._form_filter_combo.setCurrentIndex(0)
        self._form_filter_combo.blockSignals(False)
        self._caught_combo.blockSignals(True)
        self._caught_combo.setCurrentIndex(0)
        self._caught_combo.blockSignals(False)
        self._apply_top_filters()

    def _show_status_message(self, msg: str) -> None:
        self._toast_lbl.setText(msg)
        self._toast_timer.start()

    def closeEvent(self, event) -> None:  # noqa: N802
        self._ctrl.close()
        super().closeEvent(event)


def apply_dark_palette(app: QApplication) -> None:
    """Force Fusion style + complete Carbon Matte dark QPalette so no native popup/menu ever renders white."""
    app.setStyle("Fusion")
    pal = QPalette()
    bg_main = QColor("#0d0f12")
    bg_panel = QColor("#14171c")
    bg_card = QColor("#1a1e24")
    text_primary = QColor("#f3f4f6")
    text_muted = QColor("#9ca3af")
    text_disabled = QColor("#6b7280")
    crimson = QColor("#dc2626")
    white = QColor("#ffffff")

    pal.setColor(QPalette.Window, bg_main)
    pal.setColor(QPalette.WindowText, text_primary)
    pal.setColor(QPalette.Base, bg_panel)
    pal.setColor(QPalette.AlternateBase, bg_card)
    pal.setColor(QPalette.ToolTipBase, bg_card)
    pal.setColor(QPalette.ToolTipText, text_primary)
    pal.setColor(QPalette.Text, text_primary)
    pal.setColor(QPalette.PlaceholderText, text_muted)
    pal.setColor(QPalette.Button, bg_card)
    pal.setColor(QPalette.ButtonText, text_primary)
    pal.setColor(QPalette.BrightText, white)
    pal.setColor(QPalette.Highlight, crimson)
    pal.setColor(QPalette.HighlightedText, white)
    pal.setColor(QPalette.Link, QColor("#ef4444"))
    pal.setColor(QPalette.Mid, QColor("#262b34"))
    pal.setColor(QPalette.Dark, QColor("#0a0c0f"))
    pal.setColor(QPalette.Shadow, QColor("#000000"))

    pal.setColor(QPalette.Disabled, QPalette.Text, text_disabled)
    pal.setColor(QPalette.Disabled, QPalette.WindowText, text_disabled)
    pal.setColor(QPalette.Disabled, QPalette.ButtonText, text_disabled)
    app.setPalette(pal)


def load_stylesheet(app: QApplication) -> None:
    apply_dark_palette(app)
    qss_path = get_resource_path("ui_desktop/styles/carbon_crimson.qss")
    chevron_path = get_resource_path("ui_desktop/assets/chevron_down.svg").as_posix()
    if qss_path.exists():
        css = qss_path.read_text(encoding="utf-8").replace("__CHEVRON_DOWN_PATH__", chevron_path)
        app.setStyleSheet(css)


def main() -> int:
    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
    if hasattr(Qt, "AA_EnableHighDpiScaling"):
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, "AA_UseHighDpiPixmaps"):
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("kurodex.desktop.app")
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setApplicationName("KuroDex")
    app.setOrganizationName("KuroDex")
    app.setDesktopFileName("kurodex")

    icon_name = "ui_desktop/assets/kurodex_icon.ico" if sys.platform.startswith("win") else "ui_desktop/assets/kurodex_icon.png"
    icon_path = get_resource_path(icon_name)
    if not icon_path.exists():
        icon_path = get_resource_path("ui_desktop/assets/kurodex_icon.png")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    load_stylesheet(app)

    try:
        controller = AppController()
    except FileNotFoundError as exc:
        QMessageBox.critical(
            None,
            "KuroDex — Base de datos no encontrada",
            f"{exc}\n\nEjecuta primero: python -m etl.build_database",
        )
        return 1

    window = MainWindow(controller)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
