"""Main Pokédex View: 4-column catalog grid + scrollable compact historical detail panel."""

from __future__ import annotations

from ui_desktop.qt_compat import QModelIndex, QSize, Qt, QTimer, Signal
from ui_desktop.qt_compat import QColor
from ui_desktop.qt_compat import (
    QAbstractItemView,
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListView,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.i18n import tr
from core.models import AbilityInfo, GameContext, LearnsetEntry, PokemonForm
from ui_desktop.app_state import AppController
from ui_desktop.widgets.controls import (
    ClickableAbilityCard,
    HorizontalScrollArea,
    NoWheelComboBox,
    SearchableComboBox,
)
from ui_desktop.widgets.evolution_strip import EvolutionStrip
from ui_desktop.widgets.flow_layout import FlowWidget
from ui_desktop.widgets.icons import make_svg_icon
from ui_desktop.widgets.pokemon_card import (
    POKEMON_ROLE,
    PokemonCardDelegate,
    PokemonCatalogModel,
)
from ui_desktop.widgets.stat_bar import StatBarRow
from ui_desktop.widgets.type_badge import TypeBadge

QUICK_TYPE_ORDER = [
    "grass", "fire", "water", "electric", "fighting", "bug", "ground",
    "normal", "flying", "poison", "rock", "ghost", "steel",
    "psychic", "ice", "dragon", "dark", "fairy",
]


class _NumericTableItem(QTableWidgetItem):
    """Table item that sorts numerically while showing clean text (e.g. '—')."""

    def __init__(self, text: str, sort_value: int) -> None:
        super().__init__(text)
        self._sort_value = sort_value

    def __lt__(self, other: QTableWidgetItem) -> bool:
        if isinstance(other, _NumericTableItem):
            return self._sort_value < other._sort_value
        return super().__lt__(other)


class PokemonDetailPanel(QFrame):
    """Fixed-width right technical sheet with smooth inner scrolling."""

    form_navigated = Signal(int)  # form_id
    back_requested = Signal()

    def __init__(self, controller: AppController, parent=None) -> None:
        super().__init__(parent)
        self._ctrl = controller
        self._current: PokemonForm | None = None
        self._detail_game: GameContext = controller.active_game
        self._forms_for_species: list[PokemonForm] = []
        self._form_combo_ids: list[int] = []
        self._version_combo_ids: list[int] = []
        self._selected_ability: AbilityInfo | None = None
        self._shiny_mode = False
        self._all_learnset: list[LearnsetEntry] = []

        self.setProperty("surface", "panel")
        self.setFixedWidth(472)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # ---- Compact-Mode Back Bar (visible ONLY in split-screen tiling WM) ----
        self._back_btn = QPushButton(tr("back_to_catalog"))
        self._back_btn.setCursor(Qt.PointingHandCursor)
        self._back_btn.setToolTip(tr("back_to_catalog"))
        self._back_btn.clicked.connect(self.back_requested.emit)
        self._back_btn.hide()
        root.addWidget(self._back_btn, alignment=Qt.AlignLeft)

        # ---- Sticky Header: Name + Category + Controls ----
        top_title = QHBoxLayout()
        top_title.setSpacing(8)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self._name_lbl = QLabel(tr("select_pokemon_prompt"))
        self._name_lbl.setProperty("role", "detailName")
        self._name_lbl.setWordWrap(True)
        self._genus_lbl = QLabel("")
        self._genus_lbl.setProperty("role", "muted")
        title_col.addWidget(self._name_lbl)
        title_col.addWidget(self._genus_lbl)
        top_title.addLayout(title_col, stretch=1)

        self._shiny_btn = QPushButton(tr("shiny_normal_btn"))
        self._shiny_btn.setCheckable(True)
        self._shiny_btn.setProperty("variant", "togglePill")
        self._shiny_btn.setToolTip("Alternar forma Normal / Variocolor (Atajo: S)")
        self._shiny_btn.setCursor(Qt.PointingHandCursor)
        self._shiny_btn.toggled.connect(self._on_shiny_toggled)
        top_title.addWidget(self._shiny_btn, alignment=Qt.AlignTop)
        root.addLayout(top_title)

        # Controls Row: 1-click Form Pills (2-8 forms, zero Wayland popup issues!)
        # + Wayland-safe deferred ComboBox fallback (>8 forms) + single-form badge
        self._form_pills_flow = FlowWidget(h_spacing=5, v_spacing=5)
        self._form_pills_flow.hide()
        root.addWidget(self._form_pills_flow)

        self._single_form_lbl = QLabel("")
        self._single_form_lbl.setProperty("role", "pillCounter")
        self._single_form_lbl.hide()
        root.addWidget(self._single_form_lbl, alignment=Qt.AlignLeft)

        variant_row = QHBoxLayout()
        variant_row.setSpacing(8)
        self._form_combo = NoWheelComboBox()
        self._form_combo.setMinimumWidth(130)
        self._form_combo.currentIndexChanged.connect(self._on_form_combo_changed)
        variant_row.addWidget(self._form_combo, stretch=1)
        self._form_combo.hide()
        root.addLayout(variant_row)

        self._version_bar = QWidget()
        v_lay = QHBoxLayout(self._version_bar)
        v_lay.setContentsMargins(0, 0, 0, 0)
        v_lay.setSpacing(8)
        self._v_lbl = QLabel(tr("generation_label"))
        self._v_lbl.setProperty("role", "muted")
        self._version_combo = SearchableComboBox(tr("gen_filter_placeholder"))
        self._version_combo.currentIndexChanged.connect(self._on_version_combo_changed)
        v_lay.addWidget(self._v_lbl)
        v_lay.addWidget(self._version_combo, stretch=1)
        root.addWidget(self._version_bar)
        self._version_bar.hide()

        # ---- Smooth Scrollable Detail Body ----
        body_scroll = QScrollArea()
        body_scroll.setWidgetResizable(True)
        body_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._body_widget = QWidget()
        self._body_widget.setMaximumWidth(428)
        body = QVBoxLayout(self._body_widget)
        body.setContentsMargins(0, 2, 4, 4)
        body.setSpacing(10)

        # Sprite + Types (left) & 6 Stat Bars + Total (right)
        stats_row = QHBoxLayout()
        stats_row.setSpacing(14)

        left_col = QVBoxLayout()
        left_col.setAlignment(Qt.AlignCenter)
        left_col.setSpacing(6)
        self._sprite_lbl = QLabel()
        self._sprite_lbl.setFixedSize(116, 116)
        self._sprite_lbl.setAlignment(Qt.AlignCenter)
        left_col.addWidget(self._sprite_lbl, alignment=Qt.AlignCenter)

        self._type_box = QWidget()
        self._type_row = QHBoxLayout(self._type_box)
        self._type_row.setContentsMargins(0, 0, 0, 0)
        self._type_row.setSpacing(6)
        self._type_row.setAlignment(Qt.AlignCenter)
        left_col.addWidget(self._type_box)
        stats_row.addLayout(left_col)

        right_col = QVBoxLayout()
        right_col.setSpacing(4)
        self._stat_bars: dict[str, StatBarRow] = {}
        for label in ("HP", "ATQ", "DEF", "ATQ. ESP", "DEF. ESP", "VEL"):
            bar = StatBarRow(label)
            self._stat_bars[label] = bar
            right_col.addWidget(bar)

        total_row = QHBoxLayout()
        total_row.addStretch()
        self._total_lbl = QLabel("Total: 0")
        self._total_lbl.setProperty("role", "totalBadge")
        total_row.addWidget(self._total_lbl)
        right_col.addLayout(total_row)
        stats_row.addLayout(right_col, stretch=1)
        body.addLayout(stats_row)

        div1 = QFrame()
        div1.setFrameShape(QFrame.HLine)
        div1.setStyleSheet("background-color: #262b34; max-height: 1px;")
        body.addWidget(div1)

        # Interactive Evolution Chain Strip
        self._evo_strip = EvolutionStrip(self._ctrl.sprites)
        self._evo_strip.stage_clicked.connect(self._on_evolution_clicked)
        body.addWidget(self._evo_strip)

        # Dynamic Weaknesses & Resistances (proper heightForWidth containers -> zero clipping!)
        matchup_row = QHBoxLayout()
        matchup_row.setSpacing(8)

        weak_frame = QFrame()
        weak_frame.setProperty("surface", "weakness")
        weak_lay = QVBoxLayout(weak_frame)
        weak_lay.setContentsMargins(10, 8, 10, 10)
        weak_lay.setSpacing(6)
        self._weak_title = QLabel("Debilidades (2x / 4x)")
        self._weak_title.setProperty("role", "weakTitle")
        weak_lay.addWidget(self._weak_title)
        self._weak_flow = FlowWidget(h_spacing=5, v_spacing=5)
        weak_lay.addWidget(self._weak_flow)
        weak_lay.addStretch()
        matchup_row.addWidget(weak_frame, stretch=1)

        res_frame = QFrame()
        res_frame.setProperty("surface", "resistance")
        res_lay = QVBoxLayout(res_frame)
        res_lay.setContentsMargins(10, 8, 10, 10)
        res_lay.setSpacing(6)
        self._resist_title = QLabel("Resistencias (0.5x / 0x)")
        self._resist_title.setProperty("role", "resistTitle")
        res_lay.addWidget(self._resist_title)
        self._resist_flow = FlowWidget(h_spacing=5, v_spacing=5)
        res_lay.addWidget(self._resist_flow)
        res_lay.addStretch()
        matchup_row.addWidget(res_frame, stretch=1)
        body.addLayout(matchup_row)

        # Clickable Ability Description Cards (Primary & Hidden — no redundant extra buttons!)
        self._ability_desc_frame = QWidget()
        self._ability_desc_lay = QVBoxLayout(self._ability_desc_frame)
        self._ability_desc_lay.setContentsMargins(0, 0, 0, 0)
        self._ability_desc_lay.setSpacing(6)
        body.addWidget(self._ability_desc_frame)

        # Historical Data Tabs (generous height for smooth reading & scrolling)
        self._tabs = QTabWidget()
        self._tabs.setMinimumHeight(270)

        # Tab A: Movimientos
        moves_tab = QWidget()
        moves_lay = QVBoxLayout(moves_tab)
        moves_lay.setContentsMargins(0, 8, 0, 0)
        moves_lay.setSpacing(6)

        method_bar = QHBoxLayout()
        method_bar.setSpacing(4)
        self._method_group = QButtonGroup(self)
        self._method_group.setExclusive(True)
        self._method_buttons: dict[str, QPushButton] = {}
        for key, tr_key in (
            ("all", "method_all"),
            ("level-up", "method_level"),
            ("machine", "method_machine"),
            ("egg", "method_egg"),
            ("tutor", "method_tutor"),
        ):
            mbtn = QPushButton(tr(tr_key))
            mbtn.setCheckable(True)
            mbtn.setProperty("variant", "chip")
            if key == "level-up":
                mbtn.setChecked(True)
            mbtn.clicked.connect(lambda _c=False, k=key: self._render_learnset_table(k))
            self._method_group.addButton(mbtn)
            self._method_buttons[key] = mbtn
            method_bar.addWidget(mbtn)
        method_bar.addStretch()
        moves_lay.addLayout(method_bar)

        self._moves_table = QTableWidget(0, 6)
        self._moves_table.setHorizontalHeaderLabels(
            [tr("col_lvl"), tr("col_move"), tr("col_type"), tr("col_cat"), tr("col_pow"), tr("col_acc")]
        )
        self._moves_table.verticalHeader().setVisible(False)
        self._moves_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._moves_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._moves_table.setAlternatingRowColors(True)
        self._moves_table.setSortingEnabled(True)
        self._moves_table.setMinimumHeight(210)
        self._moves_table.setMinimumWidth(0)
        mh = self._moves_table.horizontalHeader()
        mh.setSectionResizeMode(0, QHeaderView.Fixed)
        self._moves_table.setColumnWidth(0, 42)
        mh.setSectionResizeMode(1, QHeaderView.Stretch)
        mh.setSectionResizeMode(2, QHeaderView.Fixed)
        self._moves_table.setColumnWidth(2, 60)
        mh.setSectionResizeMode(3, QHeaderView.Fixed)
        self._moves_table.setColumnWidth(3, 58)
        mh.setSectionResizeMode(4, QHeaderView.Fixed)
        self._moves_table.setColumnWidth(4, 38)
        mh.setSectionResizeMode(5, QHeaderView.Fixed)
        self._moves_table.setColumnWidth(5, 46)
        moves_lay.addWidget(self._moves_table, stretch=1)
        self._tabs.addTab(moves_tab, "Movimientos")

        # Tab B: Ubicaciones
        loc_tab = QWidget()
        loc_lay = QVBoxLayout(loc_tab)
        loc_lay.setContentsMargins(0, 8, 0, 0)
        self._enc_table = QTableWidget(0, 4)
        self._enc_table.setHorizontalHeaderLabels(["Ubicación", "Método", "Nivel", "Prob."])
        self._enc_table.verticalHeader().setVisible(False)
        self._enc_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._enc_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._enc_table.setAlternatingRowColors(True)
        self._enc_table.setMinimumHeight(210)
        eh = self._enc_table.horizontalHeader()
        eh.setSectionResizeMode(0, QHeaderView.Stretch)
        eh.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        eh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        eh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        loc_lay.addWidget(self._enc_table)
        self._tabs.addTab(loc_tab, "Ubicaciones")

        # Tab C: Biología & Notas Living Dex
        bio_widget = QWidget()
        bio_lay = QVBoxLayout(bio_widget)
        bio_lay.setContentsMargins(4, 8, 4, 8)
        bio_lay.setSpacing(8)

        self._flavor_lbl = QLabel("")
        self._flavor_lbl.setWordWrap(True)
        self._flavor_lbl.setStyleSheet("color: #d1d5db; line-height: 1.4;")
        bio_lay.addWidget(self._flavor_lbl)

        self._bio_grid = QGridLayout()
        self._bio_grid.setSpacing(6)
        self._bio_fields: dict[str, QLabel] = {}
        self._bio_title_labels: dict[str, QLabel] = {}
        bio_specs = [
            ("height", "bio_height"),
            ("weight", "bio_weight"),
            ("gender", "bio_gender"),
            ("capture", "bio_capture"),
            ("growth", "bio_growth"),
            ("eggs", "bio_eggs"),
        ]
        for idx, (k, tr_key) in enumerate(bio_specs):
            card = QFrame()
            card.setProperty("surface", "card")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(8, 6, 8, 6)
            cl.setSpacing(2)
            t_lbl = QLabel(tr(tr_key))
            t_lbl.setProperty("role", "muted")
            v_lbl = QLabel("—")
            v_lbl.setWordWrap(True)
            cl.addWidget(t_lbl)
            cl.addWidget(v_lbl)
            self._bio_title_labels[k] = t_lbl
            self._bio_fields[k] = v_lbl
            self._bio_grid.addWidget(card, idx // 2, idx % 2)
        bio_lay.addLayout(self._bio_grid)

        self._notes_title = QLabel(tr("personal_notes_title"))
        self._notes_title.setProperty("role", "sectionTitle")
        bio_lay.addWidget(self._notes_title)

        self._nick_input = QLineEdit()
        self._nick_input.setPlaceholderText(tr("nickname_placeholder"))
        self._notes_input = QLineEdit()
        self._notes_input.setPlaceholderText(tr("notes_placeholder"))
        self._save_notes_btn = QPushButton(tr("save_notes"))
        self._save_notes_btn.clicked.connect(self._save_personal_notes)

        bio_lay.addWidget(self._nick_input)
        bio_lay.addWidget(self._notes_input)
        bio_lay.addWidget(self._save_notes_btn, alignment=Qt.AlignRight)
        bio_lay.addStretch()
        self._tabs.addTab(bio_widget, tr("tab_biology"))

        body.addWidget(self._tabs)
        body_scroll.setWidget(self._body_widget)
        root.addWidget(body_scroll, stretch=1)

        # ---- Sticky Bottom Action Bar ----
        action_row = QHBoxLayout()
        action_row.setSpacing(10)

        self._caught_btn = QPushButton("Capturado (Living Dex)")
        self._caught_btn.setIcon(make_svg_icon("check", "#9ca3af", 16))
        self._caught_btn.setCursor(Qt.PointingHandCursor)
        self._caught_btn.clicked.connect(self._on_caught_clicked)
        action_row.addWidget(self._caught_btn, stretch=1)

        self._add_team_btn = QPushButton("+ Añadir al Equipo")
        self._add_team_btn.setProperty("variant", "primary")
        self._add_team_btn.setCursor(Qt.PointingHandCursor)
        self._add_team_btn.clicked.connect(self._on_add_team_clicked)
        action_row.addWidget(self._add_team_btn, stretch=1)

        root.addLayout(action_row)

        self._ctrl.sprites.sprite_loaded.connect(self._on_sprite_loaded)
        self._ctrl.tracker_updated.connect(self._on_tracker_updated)
        self._ctrl.language_changed.connect(self.retranslate_ui)

    def retranslate_ui(self, _lang: str = "") -> None:
        self._back_btn.setText(tr("back_to_catalog"))
        self._shiny_btn.setText(tr("shiny_active_btn") if self._shiny_mode else tr("shiny_normal_btn"))
        self._v_lbl.setText(tr("generation_label"))
        self._weak_title.setText(tr("weaknesses_title"))
        self._resist_title.setText(tr("resistances_title"))
        self._tabs.setTabText(0, tr("tab_moves"))
        self._tabs.setTabText(1, tr("tab_locations"))
        self._tabs.setTabText(2, tr("tab_biology"))
        for key, tr_key in (
            ("all", "method_all"),
            ("level-up", "method_level"),
            ("machine", "method_machine"),
            ("egg", "method_egg"),
            ("tutor", "method_tutor"),
        ):
            if key in self._method_buttons:
                self._method_buttons[key].setText(tr(tr_key))
        self._moves_table.setHorizontalHeaderLabels(
            [tr("col_lvl"), tr("col_move"), tr("col_type"), tr("col_cat"), tr("col_pow"), tr("col_acc")]
        )
        self._enc_table.setHorizontalHeaderLabels(
            [tr("col_location"), tr("col_method"), tr("col_level"), tr("col_chance")]
        )
        for k, tr_key in (
            ("height", "bio_height"),
            ("weight", "bio_weight"),
            ("gender", "bio_gender"),
            ("capture", "bio_capture"),
            ("growth", "bio_growth"),
            ("eggs", "bio_eggs"),
        ):
            if k in self._bio_title_labels:
                self._bio_title_labels[k].setText(tr(tr_key))
        self._notes_title.setText(tr("personal_notes_title"))
        self._nick_input.setPlaceholderText(tr("nickname_placeholder"))
        self._notes_input.setPlaceholderText(tr("notes_placeholder"))
        self._save_notes_btn.setText(tr("save_notes"))
        self._add_team_btn.setText(tr("add_to_team_btn"))
        self._version_combo_ids = []
        self._form_combo_ids = []
        if self._current is not None:
            reloaded = self._ctrl.repo.get_pokemon_form(
                self._current.form_id, self._detail_game.id, profile_id=self._ctrl.active_profile_id
            )
            if reloaded is not None:
                self.set_pokemon(reloaded, override_game_id=self._detail_game.id, keep_shiny=True)

    def set_compact_mode(self, compact: bool) -> None:
        self._back_btn.setVisible(compact)
        if compact:
            self.setMinimumWidth(0)
            self.setMaximumWidth(16777215)
            self._body_widget.setMaximumWidth(16777215)
        else:
            self.setFixedWidth(472)
            self._body_widget.setMaximumWidth(428)

    def toggle_shiny(self) -> None:
        self._shiny_btn.setChecked(not self._shiny_btn.isChecked())

    def reset_shiny(self) -> None:
        if self._shiny_mode or self._shiny_btn.isChecked():
            self._shiny_mode = False
            self._shiny_btn.blockSignals(True)
            self._shiny_btn.setChecked(False)
            self._shiny_btn.setText("Normal / Shiny")
            self._shiny_btn.blockSignals(False)

    def select_form(self, form_id: int) -> None:
        """Switch directly to another form of the active species without Wayland combo re-entrancy."""
        if self._current is not None and self._current.form_id == form_id:
            return
        species_id = self._current.species_id if self._current is not None else None
        if self._ctrl.active_game.is_global_catalog and species_id is not None:
            best = self._ctrl.repo.get_latest_generation_for_form(int(form_id), species_id)
            target_gid = best.id
        else:
            target_gid = self._detail_game.id
        mon = self._ctrl.repo.get_pokemon_form(
            int(form_id), target_gid, profile_id=self._ctrl.active_profile_id
        )
        if mon is None:
            mon = self._ctrl.repo.get_pokemon_form(
                int(form_id), 20, profile_id=self._ctrl.active_profile_id
            )
            target_gid = 20
        if mon is not None:
            self.set_pokemon(mon, override_game_id=target_gid, keep_shiny=True)

    def toggle_caught_current(self) -> None:
        if self._current is not None:
            self._ctrl.toggle_caught(self._current.form_id, game_id=self._detail_game.id)

    def set_pokemon(
        self,
        pokemon: PokemonForm,
        *,
        override_game_id: int | None = None,
        keep_shiny: bool = False,
    ) -> None:
        prev_species_id = self._current.species_id if self._current is not None else None
        if not keep_shiny and (prev_species_id is None or prev_species_id != pokemon.species_id):
            self.reset_shiny()

        active = self._ctrl.active_game
        pid = self._ctrl.active_profile_id

        # Inspect all forms for this species (in Global: ALL forms including Regional, Megas, Primals, G-Max)
        all_forms_for_species = self._ctrl.repo.get_forms_for_species(
            pokemon.species_id,
            active.id,
            profile_id=pid,
            include_all_forms=active.is_global_catalog,
        )
        has_extra_forms = len(all_forms_for_species) > 1

        if active.is_global_catalog:
            available_games = self._ctrl.repo.get_generations_for_form(pokemon.form_id, pokemon.species_id)
            self._version_bar.show()
            chosen_game: GameContext | None = None
            target_gid = override_game_id
            if target_gid is None:
                if not has_extra_forms:
                    target_gid = available_games[-1].id if available_games else None
                else:
                    best = self._ctrl.repo.get_latest_generation_for_form(pokemon.form_id, pokemon.species_id)
                    target_gid = best.id if best is not None else None

            sel_idx = len(available_games) - 1 if available_games else 0
            for idx, g in enumerate(available_games):
                if target_gid is not None and g.id == target_gid:
                    sel_idx = idx
                    chosen_game = g
            if available_games and chosen_game is None:
                chosen_game = available_games[sel_idx]

            # Only rebuild _version_combo when its generation list actually changed (avoids Wayland clear-in-slot bug)
            new_gen_ids = [g.id for g in available_games]
            self._version_combo.blockSignals(True)
            if new_gen_ids != self._version_combo_ids:
                self._version_combo.clear()
                for g in available_games:
                    self._version_combo.addItem(g.name, g.id)
                self._version_combo_ids = new_gen_ids
            if available_games:
                self._version_combo.setCurrentIndex(sel_idx)
            self._version_combo.blockSignals(False)

            game = chosen_game or self._ctrl.repo.get_game(20)
            reloaded = self._ctrl.repo.get_pokemon_form(pokemon.form_id, game.id, profile_id=pid)
            if reloaded is None:
                latest_form_gen = self._ctrl.repo.get_latest_generation_for_form(pokemon.form_id, pokemon.species_id)
                reloaded = self._ctrl.repo.get_pokemon_form(pokemon.form_id, latest_form_gen.id, profile_id=pid)
                if reloaded is not None:
                    game = latest_form_gen
                    idx_snap = self._version_combo.findData(game.id)
                    if idx_snap >= 0:
                        self._version_combo.blockSignals(True)
                        self._version_combo.setCurrentIndex(idx_snap)
                        self._version_combo.blockSignals(False)
                else:
                    forms_in_game = self._ctrl.repo.get_forms_for_species(pokemon.species_id, game.id, profile_id=pid)
                    reloaded = forms_in_game[0] if forms_in_game else pokemon
            pokemon = reloaded
        else:
            self._version_bar.hide()
            game = active
            reloaded = self._ctrl.repo.get_pokemon_form(pokemon.form_id, game.id, profile_id=pid)
            if reloaded is not None:
                pokemon = reloaded

        self._detail_game = game
        self._current = pokemon

        # Pokédex Number + Name (show form subtitle if non-base) & Genus
        title_text = (
            f"{pokemon.dex_number_str} {pokemon.name}"
            if pokemon.is_default or pokemon.form_name == "Base"
            else f"{pokemon.dex_number_str} {pokemon.name} — {pokemon.form_name}"
        )
        self._name_lbl.setText(title_text)
        self._genus_lbl.setText(pokemon.genus or pokemon.rarity_label)

        # Form selector:
        # - 1 form: clean read-only pill ("Forma única · Última versión (Gen X)")
        # - 2..8 forms: direct 1-click pill buttons (ZERO Wayland popup issues, instant switch!)
        # - >8 forms: Wayland-safe deferred ComboBox that NEVER clears itself on same-species switch
        self._forms_for_species = (
            all_forms_for_species
            if active.is_global_catalog
            else self._ctrl.repo.get_forms_for_species(pokemon.species_id, game.id, profile_id=pid)
        )
        self._sync_form_selector(pokemon, game)

        # Sprite & Types
        self._refresh_sprite()
        while self._type_row.count():
            item = self._type_row.takeAt(0)
            if item and item.widget():
                w = item.widget()
                w.hide()
                w.setParent(None)
                w.deleteLater()
        for t in pokemon.types:
            self._type_row.addWidget(TypeBadge(t))

        # Base Stats
        self._stat_bars["HP"].set_stat(pokemon.hp)
        self._stat_bars["ATQ"].set_stat(pokemon.atk)
        self._stat_bars["DEF"].set_stat(pokemon.defense)
        self._stat_bars["ATQ. ESP"].set_stat(pokemon.spa)
        self._stat_bars["DEF. ESP"].set_stat(pokemon.spd)
        self._stat_bars["VEL"].set_stat(pokemon.spe)
        self._total_lbl.setText(f"Total: {pokemon.bst}")

        # Evolution chain (adapts automatically to Regional, Mega, Primal, or G-Max form!)
        stages = self._ctrl.repo.get_evolution_chain(
            pokemon.species_id, game.id, form_id=pokemon.form_id
        )
        self._evo_strip.set_chain(
            stages,
            pokemon.species_id,
            game.generation_id,
            shiny=self._shiny_mode,
            active_form_id=pokemon.form_id,
        )

        # Abilities & Dynamic Weaknesses/Resistances
        self._rebuild_ability_cards(pokemon, game)
        self._refresh_matchups()

        # Learnset (inherit base species learnset for Mega/G-Max, fallback latest gen in Global mode)
        self._all_learnset = self._ctrl.repo.get_learnset(
            pokemon.form_id,
            game.id,
            fallback_to_base_form=True,
            fallback_to_latest_gen=active.is_global_catalog,
        )
        active_method = "level-up"
        for k, btn in self._method_buttons.items():
            if btn.isChecked():
                active_method = k
                break
        self._render_learnset_table(active_method)

        # Encounters
        encounters = self._ctrl.repo.get_encounters(pokemon.form_id, game.id)
        self._enc_table.clearSpans()
        self._enc_table.setRowCount(0)
        if not encounters:
            self._enc_table.setRowCount(1)
            msg = QTableWidgetItem(tr("no_wild_msg", short_name=game.short_name))
            msg.setForeground(QColor("#9ca3af"))
            self._enc_table.setItem(0, 0, msg)
            self._enc_table.setSpan(0, 0, 1, 4)
        else:
            self._enc_table.setRowCount(len(encounters))
            for r, enc in enumerate(encounters):
                self._enc_table.setItem(r, 0, QTableWidgetItem(enc.location_name))
                self._enc_table.setItem(r, 1, QTableWidgetItem(enc.method))
                self._enc_table.setItem(r, 2, QTableWidgetItem(enc.level_range_display))
                self._enc_table.setItem(r, 3, QTableWidgetItem(f"{enc.chance}%"))

        # Biology & Personal Notes
        self._flavor_lbl.setText(pokemon.flavor_text or "Sin descripción enciclopédica disponible.")
        self._bio_fields["height"].setText(f"{pokemon.height_m:.1f} m")
        self._bio_fields["weight"].setText(f"{pokemon.weight_kg:.1f} kg")
        self._bio_fields["gender"].setText(pokemon.gender_display)
        self._bio_fields["capture"].setText(str(pokemon.capture_rate))
        self._bio_fields["growth"].setText(pokemon.growth_rate or "—")
        self._bio_fields["eggs"].setText(pokemon.egg_groups or "—")
        self._nick_input.setText(pokemon.nickname)
        self._notes_input.setText(pokemon.notes)

        self._sync_caught_button(pokemon.caught)

        # 50/50 online PokéAPI supplemental fetch (strictly invisible temporary cache)
        self._ctrl.request_online_enrichment(pokemon.identifier, pokemon.species_id)

    def _rebuild_ability_cards(self, pokemon: PokemonForm, game: GameContext) -> None:
        self._selected_ability = None
        if game.has_abilities and pokemon.all_abilities:
            self._selected_ability = pokemon.all_abilities[0][0]
        self._refresh_ability_descriptions()

    def _refresh_ability_descriptions(self) -> None:
        while self._ability_desc_lay.count():
            it = self._ability_desc_lay.takeAt(0)
            if it and it.widget():
                w = it.widget()
                w.hide()
                w.setParent(None)
                w.deleteLater()

        if self._current is None:
            self._ability_desc_frame.hide()
            return
        if not self._detail_game.has_abilities:
            lbl = QLabel(tr("no_abilities_gen", roman=self._detail_game.roman_generation))
            lbl.setProperty("role", "muted")
            lbl.setAlignment(Qt.AlignCenter)
            self._ability_desc_lay.addWidget(lbl)
            self._ability_desc_frame.show()
            return
        if not self._current.all_abilities:
            self._ability_desc_frame.hide()
            return

        self._ability_desc_frame.show()
        for ab, is_hidden in self._current.all_abilities:
            is_sel = self._selected_ability is not None and self._selected_ability.id == ab.id
            card = ClickableAbilityCard(ab, is_hidden=is_hidden, selected=is_sel)
            card.clicked.connect(self._on_ability_clicked)
            self._ability_desc_lay.addWidget(card)

    def _on_ability_clicked(self, ability: AbilityInfo) -> None:
        self._selected_ability = ability
        self._refresh_ability_descriptions()
        self._refresh_matchups()

    def _refresh_matchups(self) -> None:
        self._weak_flow.clear()
        self._resist_flow.clear()
        if self._current is None:
            return

        engine = self._ctrl.repo.get_type_engine(self._detail_game.id)
        profile = engine.defensive_profile(self._current, ability=self._selected_ability)

        if not profile.weaknesses:
            lbl = QLabel(tr("none_label"))
            lbl.setProperty("role", "muted")
            self._weak_flow.addWidget(lbl)
        else:
            for t_info, mult in profile.weaknesses:
                tag = "4x" if mult >= 4.0 else (f"{mult:g}x" if mult != 2.0 else "")
                self._weak_flow.addWidget(TypeBadge(t_info, multiplier_text=tag, compact=True))

        has_any_res = bool(profile.resistances or profile.immunities)
        if not has_any_res:
            lbl = QLabel(tr("none_label"))
            lbl.setProperty("role", "muted")
            self._resist_flow.addWidget(lbl)
        else:
            for t_info in profile.immunities:
                self._resist_flow.addWidget(TypeBadge(t_info, multiplier_text="0x", compact=True))
            for t_info, mult in profile.resistances:
                tag = "¼x" if mult <= 0.25 else ""
                self._resist_flow.addWidget(TypeBadge(t_info, multiplier_text=tag, compact=True))

    def _render_learnset_table(self, method_key: str) -> None:
        entries = (
            self._all_learnset
            if method_key == "all"
            else [e for e in self._all_learnset if e.method == method_key]
        )
        if not entries and method_key == "level-up" and self._all_learnset:
            entries = self._all_learnset

        self._moves_table.setSortingEnabled(False)
        self._moves_table.clearSpans()
        if not entries:
            self._moves_table.setRowCount(1)
            msg = QTableWidgetItem(tr("no_moves_msg", short_name=self._detail_game.short_name))
            msg.setForeground(QColor("#9ca3af"))
            self._moves_table.setItem(0, 0, msg)
            self._moves_table.setSpan(0, 0, 1, 6)
            return

        self._moves_table.setRowCount(len(entries))
        for r, entry in enumerate(entries):
            mv = entry.move
            lvl_sort = entry.level if entry.method == "level-up" else 999
            lvl_item = _NumericTableItem(entry.level_display, lvl_sort)
            if entry.method == "level-up" and entry.level == 0:
                lvl_item.setToolTip(tr("lvl_evo_tip"))
            elif entry.method == "level-up" and entry.level == 1:
                lvl_item.setToolTip(tr("lvl_relearn_tip"))
            self._moves_table.setItem(r, 0, lvl_item)

            name_item = QTableWidgetItem(mv.name)
            name_item.setToolTip(mv.description)
            self._moves_table.setItem(r, 1, name_item)

            type_item = QTableWidgetItem(mv.type_info.name)
            type_item.setForeground(QColor(mv.type_info.color_hex))
            self._moves_table.setItem(r, 2, type_item)

            self._moves_table.setItem(r, 3, QTableWidgetItem(mv.category_es))
            self._moves_table.setItem(
                r, 4, _NumericTableItem(str(mv.power) if mv.power else "—", mv.power or 0)
            )
            self._moves_table.setItem(
                r, 5, _NumericTableItem(f"{mv.accuracy}%" if mv.accuracy else "—", mv.accuracy or 0)
            )
        self._moves_table.setSortingEnabled(True)
        self._moves_table.sortItems(0, Qt.AscendingOrder)

    def _sync_form_selector(self, pokemon: PokemonForm, game: GameContext) -> None:
        forms = self._forms_for_species
        new_ids = [f.form_id for f in forms]

        # Keep hidden/fallback combo always synchronized without re-entrant clear() on same species
        self._form_combo.blockSignals(True)
        if len(forms) <= 1:
            single_lbl = tr("single_form_label", roman=game.roman_generation)
            if self._form_combo_ids != [pokemon.form_id]:
                self._form_combo.clear()
                self._form_combo.addItem(single_lbl, pokemon.form_id)
                self._form_combo_ids = [pokemon.form_id]
            else:
                self._form_combo.setItemText(0, single_lbl)
            self._form_combo.setCurrentIndex(0)
            self._form_combo.setEnabled(False)
        else:
            if new_ids != self._form_combo_ids:
                self._form_combo.clear()
                for form in forms:
                    tag = {
                        "mega": " [Mega]",
                        "regional": " [Regional]",
                        "gmax": " [Gigamax]",
                        "special": " [Especial]",
                    }.get(form.form_category, "")
                    self._form_combo.addItem(tr("form_prefix", name=form.form_name, tag=tag), form.form_id)
                self._form_combo_ids = new_ids
            sel_idx = next((i for i, f in enumerate(forms) if f.form_id == pokemon.form_id), 0)
            self._form_combo.setCurrentIndex(sel_idx)
            self._form_combo.setEnabled(True)
        self._form_combo.blockSignals(False)

        # Render the appropriate UI control (single pill / 1-click form pills / combo for >8 forms)
        self._form_pills_flow.clear()
        if len(forms) <= 1:
            self._form_pills_flow.hide()
            self._form_combo.hide()
            self._single_form_lbl.setText(tr("single_form_label", roman=game.roman_generation))
            self._single_form_lbl.show()
        elif len(forms) <= 8:
            self._single_form_lbl.hide()
            self._form_combo.hide()
            for form in forms:
                is_sel = form.form_id == pokemon.form_id
                btn = QPushButton(form.form_name)
                btn.setCursor(Qt.PointingHandCursor)
                if is_sel:
                    btn.setStyleSheet(
                        "QPushButton { background-color: #dc2626; border: 1px solid #ef4444; "
                        "border-radius: 8px; padding: 5px 11px; color: #ffffff; font-weight: 700; }"
                    )
                else:
                    btn.setStyleSheet(
                        "QPushButton { background-color: #1a1e24; border: 1px solid #303744; "
                        "border-radius: 8px; padding: 5px 10px; color: #d1d5db; font-weight: 500; }"
                        "QPushButton:hover { background-color: #232833; border-color: #ef4444; color: #ffffff; }"
                    )
                fid = form.form_id
                btn.clicked.connect(lambda _c=False, target_fid=fid: self.select_form(target_fid))
                self._form_pills_flow.addWidget(btn)
            self._form_pills_flow.show()
        else:
            self._single_form_lbl.hide()
            self._form_pills_flow.hide()
            self._form_combo.show()

    def _refresh_sprite(self) -> None:
        if self._current is None:
            return
        rel = self._current.shiny_path if self._shiny_mode else self._current.sprite_path
        pm = self._ctrl.sprites.get_pixmap(
            rel,
            size=112,
            form_id=self._current.form_id,
            generation_id=self._detail_game.generation_id,
            shiny=self._shiny_mode,
            fallback_name=self._current.name,
            accent_hex=self._current.type1.color_hex,
        )
        self._sprite_lbl.setPixmap(pm)
        self._sprite_lbl.update()

    def _sync_caught_button(self, caught: bool) -> None:
        if caught:
            self._caught_btn.setProperty("variant", "caughtActive")
            self._caught_btn.setIcon(make_svg_icon("check", "#22c55e", 16))
            self._caught_btn.setText(tr("caught_btn_active"))
        else:
            self._caught_btn.setProperty("variant", "")
            self._caught_btn.setIcon(make_svg_icon("check", "#9ca3af", 16))
            self._caught_btn.setText(tr("caught_btn"))
        self._caught_btn.style().unpolish(self._caught_btn)
        self._caught_btn.style().polish(self._caught_btn)

    def _on_shiny_toggled(self, checked: bool) -> None:
        self._shiny_mode = checked
        self._shiny_btn.setText(tr("shiny_active_btn") if checked else tr("shiny_normal_btn"))
        self._refresh_sprite()
        if self._current is not None:
            stages = self._ctrl.repo.get_evolution_chain(
                self._current.species_id, self._detail_game.id, form_id=self._current.form_id
            )
            self._evo_strip.set_chain(
                stages,
                self._current.species_id,
                self._detail_game.generation_id,
                shiny=self._shiny_mode,
                active_form_id=self._current.form_id,
            )

    def _on_version_combo_changed(self, idx: int) -> None:
        if idx < 0 or self._current is None:
            return
        gid = self._version_combo.itemData(idx)
        if gid is not None and int(gid) != self._detail_game.id:
            target_gid = int(gid)
            QTimer.singleShot(0, lambda g=target_gid: self._apply_version_change(g))

    def _apply_version_change(self, target_gid: int) -> None:
        if self._current is not None and target_gid != self._detail_game.id:
            self.set_pokemon(self._current, override_game_id=target_gid, keep_shiny=True)

    def _on_form_combo_changed(self, idx: int) -> None:
        if idx < 0:
            return
        form_id = self._form_combo.itemData(idx)
        if form_id is not None and (self._current is None or int(form_id) != self._current.form_id):
            target_fid = int(form_id)
            QTimer.singleShot(0, lambda f=target_fid: self.select_form(f))

    def _on_evolution_clicked(self, form_id: int) -> None:
        self.form_navigated.emit(form_id)

    def _on_caught_clicked(self) -> None:
        if self._current is not None:
            self._ctrl.toggle_caught(self._current.form_id, game_id=self._detail_game.id)

    def _on_add_team_clicked(self) -> None:
        if self._current is not None:
            self._ctrl.request_add_to_team(self._current, self._selected_ability)

    def _save_personal_notes(self) -> None:
        if self._current is not None:
            self._ctrl.update_tracker_notes(
                self._current.form_id,
                self._nick_input.text(),
                self._notes_input.text(),
                game_id=self._detail_game.id,
            )

    def _on_catalog_sprite_loaded(self, _rel_path: str) -> None:
        vp = self._list_view.viewport()
        if vp is not None:
            vp.update()

    def _on_tracker_updated(self, form_id: int, caught: bool, shiny_caught: bool) -> None:
        if self._current is not None and self._current.form_id == form_id:
            self._current.caught = caught
            self._current.shiny_caught = shiny_caught
            self._sync_caught_button(caught)

    def _on_sprite_loaded(self, rel_path: str) -> None:
        if self._current is not None and rel_path in (self._current.sprite_path, self._current.shiny_path):
            self._refresh_sprite()


class PokedexView(QWidget):
    """Primary Pokédex view: side-by-side on wide screens, Master-Detail drill-down in tiling WMs."""

    quick_type_changed = Signal(object)  # int | None
    compact_detail_visibility_changed = Signal(bool)

    def __init__(self, controller: AppController, parent=None) -> None:
        super().__init__(parent)
        self._ctrl = controller
        self._compact = False
        self._compact_showing_detail = False
        self._just_toggled_star = False
        self._regional_only = False
        self._search_text = ""
        self._filter_type1: int | None = None
        self._filter_type2: int | None = None
        self._filter_rarity = "all"
        self._filter_caught = "all"
        self._filter_form = "default"

        # Clean QHBoxLayout instead of QSplitter so catalog fills 100% of remaining width (zero dead right gap!)
        self._main_row = QHBoxLayout(self)
        self._main_row.setContentsMargins(0, 0, 0, 0)
        self._main_row.setSpacing(12)

        # Center Catalog Panel
        self._catalog_panel = QFrame()
        self._catalog_panel.setProperty("surface", "panel")
        cat_lay = QVBoxLayout(self._catalog_panel)
        cat_lay.setContentsMargins(14, 12, 14, 12)
        cat_lay.setSpacing(10)

        head_row = QHBoxLayout()
        head_row.setSpacing(8)
        self._title_lbl = QLabel("Catálogo de Especies")
        self._title_lbl.setProperty("role", "pageTitle")
        head_row.addWidget(self._title_lbl)
        head_row.addStretch()

        self._scope_btn = QPushButton("Solo Regional")
        self._scope_btn.setCheckable(True)
        self._scope_btn.setChecked(False)
        self._scope_btn.setToolTip("Alternar entre Pokédex Regional y todas las especies hasta esta generación")
        self._scope_btn.setCursor(Qt.PointingHandCursor)
        self._scope_btn.toggled.connect(self._on_scope_toggled)
        head_row.addWidget(self._scope_btn)

        self._counter_lbl = QLabel("0 especies registradas")
        self._counter_lbl.setProperty("role", "pillCounter")
        head_row.addWidget(self._counter_lbl)
        cat_lay.addLayout(head_row)

        # Smooth Horizontal-Wheel Quick Type Tabs Bar
        tabs_scroll = HorizontalScrollArea()
        tabs_scroll.setFixedHeight(44)
        self._type_tabs_host = QWidget()
        self._type_tabs_lay = QHBoxLayout(self._type_tabs_host)
        self._type_tabs_lay.setContentsMargins(0, 2, 0, 4)
        self._type_tabs_lay.setSpacing(4)
        self._type_tab_group = QButtonGroup(self)
        self._type_tab_group.setExclusive(True)
        self._type_tab_buttons: dict[int | None, QPushButton] = {}
        tabs_scroll.setWidget(self._type_tabs_host)
        cat_lay.addWidget(tabs_scroll)

        # High-performance Catalog ListView
        self._model = PokemonCatalogModel(self)
        self._delegate = PokemonCardDelegate(self._ctrl.sprites, self)
        self._delegate.star_clicked.connect(self._on_star_clicked)

        self._list_view = QListView()
        self._list_view.setObjectName("catalogList")
        self._list_view.setModel(self._model)
        self._list_view.setItemDelegate(self._delegate)
        self._list_view.setViewMode(QListView.IconMode)
        self._list_view.setResizeMode(QListView.Adjust)
        self._list_view.setMovement(QListView.Static)
        self._list_view.setUniformItemSizes(True)
        self._list_view.setLayoutMode(QListView.Batched)
        self._list_view.setBatchSize(32)
        self._list_view.setSpacing(4)
        self._list_view.setWrapping(True)
        self._list_view.setSelectionMode(QAbstractItemView.SingleSelection)
        self._list_view.setMouseTracking(True)
        self._list_view.selectionModel().currentChanged.connect(self._on_current_changed)
        self._list_view.clicked.connect(self._on_card_clicked)
        self._list_view.activated.connect(self._on_card_clicked)
        cat_lay.addWidget(self._list_view, stretch=1)

        self._main_row.addWidget(self._catalog_panel, stretch=1)

        # Right / Full-area Detail Panel
        self._detail = PokemonDetailPanel(self._ctrl)
        self._detail.form_navigated.connect(self.focus_form_id)
        self._detail.back_requested.connect(self.show_catalog_in_compact)
        self._main_row.addWidget(self._detail, stretch=0)

        # Signals
        self._ctrl.game_changed.connect(self._on_game_changed)
        self._ctrl.profile_changed.connect(lambda _p: self.refresh_catalog())
        self._ctrl.tracker_updated.connect(self._on_tracker_updated)
        self._ctrl.grid_columns_changed.connect(self._recalc_card_sizes)
        self._ctrl.language_changed.connect(self.retranslate_ui)
        self._ctrl.sprites.sprite_loaded.connect(self._on_catalog_sprite_loaded)

        self._rebuild_quick_type_tabs()
        self.refresh_catalog()

    @property
    def detail_panel(self) -> PokemonDetailPanel:
        return self._detail

    def set_compact_mode(self, compact: bool) -> None:
        self._compact = compact
        self._detail.set_compact_mode(compact)
        if compact:
            # Start showing ONLY the Pokémon catalog; selecting one drills into full-area Detail
            self._compact_showing_detail = False
            self._catalog_panel.show()
            self._detail.hide()
            self._main_row.setStretchFactor(self._catalog_panel, 1)
            self._main_row.setStretchFactor(self._detail, 1)
            self.compact_detail_visibility_changed.emit(False)
        else:
            self._compact_showing_detail = False
            self._catalog_panel.show()
            self._detail.show()
            self._main_row.setStretchFactor(self._catalog_panel, 1)
            self._main_row.setStretchFactor(self._detail, 0)
            self.compact_detail_visibility_changed.emit(False)
        self._recalc_card_sizes()

    def show_catalog_in_compact(self) -> None:
        if self._compact and self._compact_showing_detail:
            self._compact_showing_detail = False
            self._detail.reset_shiny()
            self._detail.hide()
            self._catalog_panel.show()
            self.compact_detail_visibility_changed.emit(False)
            self._recalc_card_sizes()

    def show_detail_in_compact(self) -> None:
        if self._compact:
            self._compact_showing_detail = True
            self._catalog_panel.hide()
            self._detail.show()
            self.compact_detail_visibility_changed.emit(True)

    def _on_star_clicked(self, form_id: int) -> None:
        self._just_toggled_star = True
        self._ctrl.toggle_caught(form_id)

    def _on_card_clicked(self, index: QModelIndex) -> None:
        if self._just_toggled_star:
            self._just_toggled_star = False
            return
        if not index.isValid():
            return
        mon: PokemonForm | None = index.data(POKEMON_ROLE)
        if mon is not None:
            self._detail.set_pokemon(mon)
            self._ctrl.select_pokemon(mon)
            if self._compact:
                self.show_detail_in_compact()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._recalc_card_sizes()

    def _recalc_card_sizes(self, _cols: int | None = None) -> None:
        avail_w = max(280, self._list_view.viewport().width() - 16)
        if self._compact:
            cols = max(2, min(3, avail_w // 185))
        else:
            cols = self._ctrl.grid_columns
        cell_w = max(152, avail_w // cols)
        card_w = cell_w - 6
        card_h = max(172, min(204, int(card_w * 0.94)))
        self._delegate.set_card_size(QSize(card_w, card_h))
        self._list_view.setGridSize(QSize(cell_w, card_h + 6))

    def retranslate_ui(self, _lang: str = "") -> None:
        self._rebuild_quick_type_tabs()
        self.refresh_catalog()

    def apply_filters(
        self,
        *,
        search: str | None = None,
        type1_id: int | None = ...,
        type2_id: int | None = ...,
        rarity: str | None = None,
        caught: str | None = None,
        form_filter: str | None = None,
    ) -> None:
        if search is not None:
            self._search_text = search
        if type1_id is not ...:
            self._filter_type1 = type1_id
            btn = self._type_tab_buttons.get(type1_id)
            if btn and not btn.isChecked():
                btn.setChecked(True)
        if type2_id is not ...:
            self._filter_type2 = type2_id
        if rarity is not None:
            self._filter_rarity = rarity
        if caught is not None:
            self._filter_caught = caught
        if form_filter is not None:
            self._filter_form = form_filter
        self.refresh_catalog()

    def _rebuild_quick_type_tabs(self) -> None:
        for btn in list(self._type_tab_group.buttons()):
            self._type_tab_group.removeButton(btn)
        while self._type_tabs_lay.count():
            item = self._type_tabs_lay.takeAt(0)
            if item and item.widget():
                w = item.widget()
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self._type_tab_buttons.clear()

        all_btn = QPushButton(tr("tab_all"))
        all_btn.setCheckable(True)
        all_btn.setChecked(self._filter_type1 is None)
        all_btn.setProperty("variant", "chip")
        all_btn.setCursor(Qt.PointingHandCursor)
        all_btn.clicked.connect(lambda: self._on_quick_type_clicked(None))
        self._type_tab_group.addButton(all_btn)
        self._type_tabs_lay.addWidget(all_btn)
        self._type_tab_buttons[None] = all_btn

        types = self._ctrl.repo.list_types(self._ctrl.active_game.generation_id)
        order_idx = {ident: i for i, ident in enumerate(QUICK_TYPE_ORDER)}
        types.sort(key=lambda t: order_idx.get(t.identifier, 99))

        for t in types:
            btn = QPushButton(t.name)
            btn.setCheckable(True)
            btn.setChecked(self._filter_type1 == t.id)
            btn.setProperty("variant", "chip")
            btn.setCursor(Qt.PointingHandCursor)
            tid = t.id
            btn.clicked.connect(lambda _c=False, type_id=tid: self._on_quick_type_clicked(type_id))
            self._type_tab_group.addButton(btn)
            self._type_tabs_lay.addWidget(btn)
            self._type_tab_buttons[tid] = btn
        self._type_tabs_lay.addStretch()

    def _on_quick_type_clicked(self, type_id: int | None) -> None:
        self._filter_type1 = type_id
        self.quick_type_changed.emit(type_id)
        self.refresh_catalog()

    def _on_scope_toggled(self, checked: bool) -> None:
        self._regional_only = checked
        game = self._ctrl.active_game
        self._scope_btn.setText(
            tr("scope_regional") if checked else tr("scope_national", roman=game.roman_generation)
        )
        self.refresh_catalog()

    def _on_game_changed(self, game: GameContext) -> None:
        self._delegate.set_generation_id(game.generation_id)
        self._filter_type1 = None
        self._filter_type2 = None
        self._filter_form = "default"
        self._scope_btn.setVisible(not game.is_global_catalog)
        self._scope_btn.setText(
            tr("scope_regional") if self._regional_only else tr("scope_national", roman=game.roman_generation)
        )
        self._rebuild_quick_type_tabs()
        self.refresh_catalog()

    def refresh_catalog(self) -> None:
        game = self._ctrl.active_game
        self._delegate.set_generation_id(game.generation_id)
        self._scope_btn.setVisible(not game.is_global_catalog)
        self._title_lbl.setText(tr("catalog_title", region=game.region_title))

        items = self._ctrl.repo.list_pokemon(
            game.id,
            regional_only=self._regional_only,
            include_alt_forms=False,
            form_filter=self._filter_form,
            search=self._search_text,
            type_id=self._filter_type1,
            type2_id=self._filter_type2,
            rarity=self._filter_rarity,
            caught_filter=self._filter_caught,
            profile_id=self._ctrl.active_profile_id,
        )
        self._model.set_items(items)
        counter_key = "counter_species" if self._filter_form == "default" else "counter_forms"
        self._counter_lbl.setText(tr(counter_key, count=len(items)))
        self._recalc_card_sizes()

        if items:
            first_idx = self._model.index(0, 0)
            sel_model = self._list_view.selectionModel()
            sel_model.blockSignals(True)
            self._list_view.setCurrentIndex(first_idx)
            sel_model.blockSignals(False)
            self._detail.set_pokemon(items[0])
            self._ctrl.select_pokemon(items[0])

    def focus_form_id(self, form_id: int) -> None:
        row = self._model.row_for_form_id(form_id)
        if row >= 0:
            idx = self._model.index(row, 0)
            sel_model = self._list_view.selectionModel()
            sel_model.blockSignals(True)
            self._list_view.setCurrentIndex(idx)
            self._list_view.scrollTo(idx)
            sel_model.blockSignals(False)
        mon = self._ctrl.repo.get_pokemon_form(
            form_id, self._ctrl.active_game.id, profile_id=self._ctrl.active_profile_id
        )
        if mon is not None:
            self._detail.set_pokemon(mon, keep_shiny=True)
            self._ctrl.select_pokemon(mon)

    def _on_current_changed(self, current: QModelIndex, _previous: QModelIndex) -> None:
        if not current.isValid():
            return
        mon: PokemonForm | None = current.data(POKEMON_ROLE)
        if mon is not None:
            self._detail.set_pokemon(mon)
            self._ctrl.select_pokemon(mon)

    def _on_catalog_sprite_loaded(self, _rel_path: str) -> None:
        vp = self._list_view.viewport()
        if vp is not None:
            vp.update()

    def _on_tracker_updated(self, form_id: int, caught: bool, shiny_caught: bool) -> None:
        self._model.update_caught_state(form_id, caught, shiny_caught)
        if self._filter_caught != "all":
            self.refresh_catalog()
