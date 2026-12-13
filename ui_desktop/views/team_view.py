"""Strategic Team Builder & Analyzer View (6 slots, defensive matrix, speed tiers, recommender, Showdown)."""

from __future__ import annotations

from ui_desktop.qt_compat import Qt, Signal
from ui_desktop.qt_compat import QColor
from ui_desktop.qt_compat import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core import (
    AbilityInfo,
    GameContext,
    MoveInfo,
    NatureInfo,
    PokemonForm,
    Recommendation,
    TeamAnalyzer,
    TeamMember,
    TeamRecommender,
    export_showdown,
    import_showdown,
)
from core.i18n import tr
from ui_desktop.app_state import AppController, SpriteManager
from ui_desktop.widgets.controls import NoWheelComboBox, SearchableComboBox
from ui_desktop.widgets.ds_list_delegate import (
    DS_POKEMON_ROLE,
    DsPokemonListDelegate,
    DsPokemonPickerDialog,
)
from ui_desktop.widgets.flow_layout import FlowWidget
from ui_desktop.widgets.type_badge import TypeBadge

_PokemonPickerDialog = DsPokemonPickerDialog


class _ShowdownDialog(QDialog):
    """Import / Export Pokémon Showdown plain-text dialog."""

    def __init__(self, initial_text: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("showdown_title"))
        self.resize(560, 440)
        self.imported_text: str | None = None

        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        hint = QLabel(tr("showdown_hint"))
        hint.setWordWrap(True)
        hint.setProperty("role", "muted")
        lay.addWidget(hint)

        self._editor = QPlainTextEdit()
        self._editor.setPlainText(initial_text)
        lay.addWidget(self._editor, stretch=1)

        row = QHBoxLayout()
        copy_btn = QPushButton(tr("showdown_copy"))
        copy_btn.clicked.connect(self._copy)
        row.addWidget(copy_btn)
        row.addStretch()

        cancel_btn = QPushButton(tr("showdown_close"))
        cancel_btn.clicked.connect(self.reject)
        row.addWidget(cancel_btn)

        import_btn = QPushButton(tr("showdown_import"))
        import_btn.setProperty("variant", "primary")
        import_btn.clicked.connect(self._do_import)
        row.addWidget(import_btn)
        lay.addLayout(row)

    def _copy(self) -> None:
        self._editor.selectAll()
        self._editor.copy()

    def _do_import(self) -> None:
        self.imported_text = self._editor.toPlainText()
        self.accept()


class _TeamSlotCard(QFrame):
    """Single editable slot (1 of 6) inside the Team Builder."""

    slot_changed = Signal()
    pick_requested = Signal(int)
    remove_requested = Signal(int)

    def __init__(self, slot_index: int, controller: AppController, parent=None) -> None:
        super().__init__(parent)
        self._slot_index = slot_index
        self._ctrl = controller
        self._member: TeamMember | None = None
        self._learnset_moves: list[MoveInfo] = []

        self.setProperty("surface", "card")
        self.setMinimumHeight(255)
        self.setMinimumWidth(0)

        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(10, 10, 10, 10)
        self._root.setSpacing(6)

        # Empty State
        self._empty_box = QWidget()
        el = QVBoxLayout(self._empty_box)
        el.setAlignment(Qt.AlignCenter)
        self._add_btn = QPushButton(tr("team_slot_add", slot=slot_index + 1))
        self._add_btn.setCursor(Qt.PointingHandCursor)
        self._add_btn.setMinimumHeight(74)
        self._add_btn.clicked.connect(lambda: self.pick_requested.emit(self._slot_index))
        el.addWidget(self._add_btn)
        self._root.addWidget(self._empty_box)

        # Filled State
        self._filled_box = QWidget()
        fl = QVBoxLayout(self._filled_box)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.setSpacing(5)

        top = QHBoxLayout()
        top.setSpacing(8)
        self._sprite_lbl = QLabel()
        self._sprite_lbl.setFixedSize(48, 48)
        self._sprite_lbl.setAlignment(Qt.AlignCenter)
        top.addWidget(self._sprite_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self._name_lbl = QLabel("")
        font = self._name_lbl.font()
        font.setBold(True)
        self._name_lbl.setFont(font)
        self._role_lbl = QLabel("")
        self._role_lbl.setProperty("role", "muted")
        self._types_row = QHBoxLayout()
        self._types_row.setSpacing(4)
        title_col.addWidget(self._name_lbl)
        title_col.addWidget(self._role_lbl)
        title_col.addLayout(self._types_row)
        top.addLayout(title_col, stretch=1)

        self._rem_btn = QPushButton("×")
        self._rem_btn.setFixedSize(28, 28)
        self._rem_btn.setStyleSheet("padding: 0px; font-size: 16px; font-weight: 700; color: #f87171;")
        self._rem_btn.setToolTip(tr("team_remove_tip"))
        self._rem_btn.setCursor(Qt.PointingHandCursor)
        self._rem_btn.clicked.connect(lambda: self.remove_requested.emit(self._slot_index))
        top.addWidget(self._rem_btn, alignment=Qt.AlignTop)
        fl.addLayout(top)

        # Ability & Nature row
        ab_nat = QHBoxLayout()
        ab_nat.setSpacing(6)
        self._ability_combo = NoWheelComboBox()
        self._ability_combo.currentIndexChanged.connect(self._on_edits)
        ab_nat.addWidget(self._ability_combo, stretch=1)

        self._nature_combo = SearchableComboBox(tr("team_nature_ph"))
        self._nature_combo.currentIndexChanged.connect(self._on_edits)
        ab_nat.addWidget(self._nature_combo, stretch=1)
        fl.addLayout(ab_nat)

        self._item_input = QLineEdit()
        self._item_input.setPlaceholderText(tr("team_item_ph"))
        self._item_input.textChanged.connect(self._on_edits)
        fl.addWidget(self._item_input)

        # 4 Move dropdowns (2x2 grid)
        mv_grid = QGridLayout()
        mv_grid.setSpacing(5)
        self._move_combos: list[SearchableComboBox] = []
        for idx in range(4):
            cb = SearchableComboBox(tr("team_move_ph", n=idx + 1))
            cb.currentIndexChanged.connect(self._on_edits)
            self._move_combos.append(cb)
            mv_grid.addWidget(cb, idx // 2, idx % 2)
        fl.addLayout(mv_grid)

        self._root.addWidget(self._filled_box)
        self._filled_box.hide()
        self._ctrl.sprites.sprite_loaded.connect(self._on_sprite_loaded)

    def _on_sprite_loaded(self, rel_path: str) -> None:
        if self._member is not None and rel_path == self._member.pokemon.sprite_path:
            pm = self._ctrl.sprites.get_pixmap(
                self._member.pokemon.sprite_path,
                size=46,
                form_id=self._member.pokemon.form_id,
                generation_id=self._ctrl.active_game.generation_id,
                fallback_name=self._member.pokemon.name,
                accent_hex=self._member.pokemon.type1.color_hex,
            )
            self._sprite_lbl.setPixmap(pm)

    @property
    def member(self) -> TeamMember | None:
        return self._member

    def set_role_text(self, role_text: str) -> None:
        self._role_lbl.setText(role_text)

    def set_member(self, member: TeamMember | None) -> None:
        self._member = member
        if member is None:
            self._filled_box.hide()
            self._empty_box.show()
            return

        self._empty_box.hide()
        self._filled_box.show()

        game = self._ctrl.active_game
        mon = member.pokemon
        self._name_lbl.setText(mon.labeled_name)
        pm = self._ctrl.sprites.get_pixmap(
            mon.sprite_path,
            size=46,
            form_id=mon.form_id,
            generation_id=game.generation_id,
            fallback_name=mon.name,
            accent_hex=mon.type1.color_hex,
        )
        self._sprite_lbl.setPixmap(pm)

        while self._types_row.count():
            it = self._types_row.takeAt(0)
            if it and it.widget():
                w = it.widget()
                w.hide()
                w.setParent(None)
                w.deleteLater()
        for t in mon.types:
            self._types_row.addWidget(TypeBadge(t, compact=True))
        self._types_row.addStretch()

        # Populate Abilities
        self._ability_combo.blockSignals(True)
        self._ability_combo.clear()
        if game.has_abilities and mon.all_abilities:
            self._ability_combo.setEnabled(True)
            sel_ab_idx = 0
            for idx, (ab, is_hidden) in enumerate(mon.all_abilities):
                self._ability_combo.addItem(f"{ab.name}{tr('team_hidden_short') if is_hidden else ''}", ab)
                if member.active_ability and ab.id == member.active_ability.id:
                    sel_ab_idx = idx
            self._ability_combo.setCurrentIndex(sel_ab_idx)
        else:
            self._ability_combo.setEnabled(False)
            self._ability_combo.addItem(tr("team_no_ability"), None)
        self._ability_combo.blockSignals(False)

        # Populate Natures
        self._nature_combo.blockSignals(True)
        self._nature_combo.clear()
        self._nature_combo.addItem(tr("team_nature_ph"), None)
        sel_nat_idx = 0
        for idx, nat in enumerate(self._ctrl.repo.list_natures(), start=1):
            self._nature_combo.addItem(f"{nat.name} ({nat.summary_es})", nat)
            if member.nature and nat.id == member.nature.id:
                sel_nat_idx = idx
        self._nature_combo.setCurrentIndex(sel_nat_idx)
        self._nature_combo.blockSignals(False)

        self._item_input.blockSignals(True)
        self._item_input.setText(member.item)
        self._item_input.blockSignals(False)

        # Populate 4 Move combos from exact game learnset
        learnset = self._ctrl.repo.get_learnset(mon.form_id, game.id)
        seen_ids: set[int] = set()
        unique_moves: list[MoveInfo] = []
        for entry in learnset:
            if entry.move.id not in seen_ids:
                seen_ids.add(entry.move.id)
                unique_moves.append(entry.move)
        unique_moves.sort(key=lambda m: (m.category == "status", -(m.power or 0), m.name))
        self._learnset_moves = unique_moves

        for idx, cb in enumerate(self._move_combos):
            cb.blockSignals(True)
            cb.clear()
            cb.addItem(tr("team_move_ph", n=idx + 1), None)
            chosen_id = member.moves[idx].id if idx < len(member.moves) else None
            sel_m_idx = 0
            for m_idx, mv in enumerate(unique_moves, start=1):
                cb.addItem(f"{mv.name} ({mv.type_info.name})", mv)
                if chosen_id is not None and mv.id == chosen_id:
                    sel_m_idx = m_idx
            cb.setCurrentIndex(sel_m_idx)
            cb.blockSignals(False)

    def retranslate_ui(self) -> None:
        self._add_btn.setText(tr("team_slot_add", slot=self._slot_index + 1))
        self._rem_btn.setToolTip(tr("team_remove_tip"))
        self._item_input.setPlaceholderText(tr("team_item_ph"))
        if self._member is not None:
            reloaded = self._ctrl.repo.get_pokemon_form(
                self._member.pokemon.form_id, self._ctrl.active_game.id, profile_id=self._ctrl.active_profile_id
            )
            if reloaded is not None:
                self._member.pokemon = reloaded
            self.set_member(self._member)

    def _on_edits(self) -> None:
        if self._member is None:
            return
        self._member.active_ability = self._ability_combo.currentData()
        self._member.nature = self._nature_combo.currentData()
        self._member.item = self._item_input.text().strip()
        moves: list[MoveInfo] = []
        for cb in self._move_combos:
            mv = cb.currentData()
            if mv is not None:
                moves.append(mv)
        self._member.moves = moves
        self.slot_changed.emit()


class TeamView(QWidget):
    """6-slot Team Builder with live Defensive Matrix, Offensive Coverage, Speed Tiers, Recommender & Showdown."""

    def __init__(self, controller: AppController, parent=None) -> None:
        super().__init__(parent)
        self._ctrl = controller
        self._slots: list[TeamMember | None] = [None] * 6
        self._current_team_id: int | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        # Top Toolbar (adaptive 1-row wide / 2-row compact)
        toolbar = QFrame()
        toolbar.setProperty("surface", "panel")
        self._tb_grid = QGridLayout(toolbar)
        self._tb_grid.setContentsMargins(14, 10, 14, 10)
        self._tb_grid.setHorizontalSpacing(8)
        self._tb_grid.setVerticalSpacing(6)

        self._saved_combo = NoWheelComboBox()
        self._saved_combo.setMinimumWidth(140)
        self._saved_combo.currentIndexChanged.connect(self._on_saved_team_selected)

        self._team_name_input = QLineEdit(tr("team_default_name"))
        self._team_name_input.setMinimumWidth(130)
        self._team_name_input.setPlaceholderText(tr("team_name_ph"))

        self._save_btn = QPushButton(tr("btn_save"))
        self._save_btn.clicked.connect(self._save_current_team)

        self._new_btn = QPushButton(tr("btn_clear"))
        self._new_btn.clicked.connect(self._clear_team)

        self._del_btn = QPushButton(tr("btn_delete"))
        self._del_btn.clicked.connect(self._delete_current_team)

        self._showdown_btn = QPushButton("Showdown")
        self._showdown_btn.setToolTip(tr("showdown_tip"))
        self._showdown_btn.clicked.connect(self._open_showdown_dialog)

        self._suggest_btn = QPushButton(tr("btn_suggest"))
        self._suggest_btn.setProperty("variant", "primary")
        self._suggest_btn.clicked.connect(self._run_recommender)

        self._layout_toolbar(compact=False)
        root.addWidget(toolbar)

        # Scrollable workspace: 6 Team Slots + Real-Time Analysis Tabs
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(0, 0, 0, 0)
        body_lay.setSpacing(12)

        # 6 Slots Grid (3x2 wide, 2x3 compact)
        self._slots_grid = QGridLayout()
        self._slots_grid.setSpacing(10)
        self._slot_cards: list[_TeamSlotCard] = []
        for idx in range(6):
            card = _TeamSlotCard(idx, self._ctrl)
            card.pick_requested.connect(self._pick_for_slot)
            card.remove_requested.connect(self._remove_slot)
            card.slot_changed.connect(self._reanalyze)
            self._slot_cards.append(card)
        self._layout_slots_grid(compact=False)
        body_lay.addLayout(self._slots_grid)

        # Analysis Dashboard Panel
        dash = QFrame()
        dash.setProperty("surface", "panel")
        dl = QVBoxLayout(dash)
        dl.setContentsMargins(16, 14, 16, 14)
        dl.setSpacing(10)

        # Header + Score + Alerts
        dhead = QHBoxLayout()
        self._dtitle = QLabel(tr("team_diag_title"))
        self._dtitle.setProperty("role", "pageTitle")
        dhead.addWidget(self._dtitle)
        dhead.addStretch()

        self._score_lbl = QLabel(tr("team_balance", score=0))
        self._score_lbl.setProperty("role", "totalBadge")
        dhead.addWidget(self._score_lbl)
        dl.addLayout(dhead)

        self._alerts_box = QVBoxLayout()
        self._alerts_box.setSpacing(6)
        dl.addLayout(self._alerts_box)

        self._analysis_tabs = QTabWidget()

        # Tab 1: Defensive Matrix
        self._matrix_table = QTableWidget(0, 4)
        self._matrix_table.verticalHeader().setVisible(False)
        self._matrix_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._matrix_table.setAlternatingRowColors(True)
        self._matrix_table.setMinimumHeight(340)
        self._analysis_tabs.addTab(self._matrix_table, tr("team_tab_matrix"))

        # Tab 2: Offensive Coverage & Roles
        off_tab = QWidget()
        off_lay = QVBoxLayout(off_tab)
        off_lay.setContentsMargins(6, 10, 6, 6)
        off_lay.setSpacing(10)

        self._split_summary = QLabel(tr("team_offense_empty"))
        self._split_summary.setWordWrap(True)
        off_lay.addWidget(self._split_summary)

        self._cov_title = QLabel(tr("team_covered_title"))
        self._cov_title.setProperty("role", "resistTitle")
        off_lay.addWidget(self._cov_title)
        self._covered_flow = FlowWidget(h_spacing=5, v_spacing=5)
        off_lay.addWidget(self._covered_flow)

        self._uncov_title = QLabel(tr("team_uncovered_title"))
        self._uncov_title.setProperty("role", "weakTitle")
        off_lay.addWidget(self._uncov_title)
        self._uncovered_flow = FlowWidget(h_spacing=5, v_spacing=5)
        off_lay.addWidget(self._uncovered_flow)
        off_lay.addStretch()
        self._analysis_tabs.addTab(off_tab, tr("team_tab_offense"))

        # Tab 3: Speed Tiers
        self._speed_table = QTableWidget(0, 4)
        self._speed_table.setHorizontalHeaderLabels(
            ["Pokémon", tr("team_speed_col_base"), tr("team_speed_col_eff"), tr("team_speed_col_ref")]
        )
        self._speed_table.verticalHeader().setVisible(False)
        self._speed_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._speed_table.setAlternatingRowColors(True)
        sh = self._speed_table.horizontalHeader()
        sh.setSectionResizeMode(0, QHeaderView.Stretch)
        sh.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        sh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        sh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self._analysis_tabs.addTab(self._speed_table, tr("team_tab_speed"))

        # Tab 4: Smart Recommender
        rec_tab = QWidget()
        self._rec_lay = QVBoxLayout(rec_tab)
        self._rec_lay.setContentsMargins(6, 10, 6, 6)
        self._rec_lay.setSpacing(8)
        self._rec_hint = QLabel(tr("team_rec_hint"))
        self._rec_hint.setProperty("role", "muted")
        self._rec_lay.addWidget(self._rec_hint)
        self._rec_lay.addStretch()
        self._analysis_tabs.addTab(rec_tab, tr("team_tab_recs"))

        dl.addWidget(self._analysis_tabs)
        body_lay.addWidget(dash)
        scroll.setWidget(body)
        root.addWidget(scroll, stretch=1)

        self._ctrl.game_changed.connect(self._on_game_changed)
        self._ctrl.language_changed.connect(self.retranslate_ui)
        self._ctrl.add_to_team_requested.connect(self.add_pokemon_to_next_slot)
        self._ctrl.add_member_to_team_requested.connect(self.add_member_to_next_slot)

        self._refresh_saved_teams_combo()
        self._reanalyze()

    def retranslate_ui(self, _lang: str = "") -> None:
        self._team_name_input.setPlaceholderText(tr("team_name_ph"))
        self._save_btn.setText(tr("btn_save"))
        self._new_btn.setText(tr("btn_clear"))
        self._del_btn.setText(tr("btn_delete"))
        self._showdown_btn.setToolTip(tr("showdown_tip"))
        self._suggest_btn.setText(tr("btn_suggest"))
        self._dtitle.setText(tr("team_diag_title"))
        self._analysis_tabs.setTabText(0, tr("team_tab_matrix"))
        self._analysis_tabs.setTabText(1, tr("team_tab_offense"))
        self._analysis_tabs.setTabText(2, tr("team_tab_speed"))
        self._analysis_tabs.setTabText(3, tr("team_tab_recs"))
        self._cov_title.setText(tr("team_covered_title"))
        self._uncov_title.setText(tr("team_uncovered_title"))
        self._speed_table.setHorizontalHeaderLabels(
            ["Pokémon", tr("team_speed_col_base"), tr("team_speed_col_eff"), tr("team_speed_col_ref")]
        )
        self._refresh_saved_teams_combo()
        for card in self._slot_cards:
            card.retranslate_ui()
        self._reanalyze()

    def _layout_toolbar(self, compact: bool) -> None:
        while self._tb_grid.count():
            self._tb_grid.takeAt(0)
        for c in range(8):
            self._tb_grid.setColumnStretch(c, 0)
        if compact:
            self._tb_grid.addWidget(self._saved_combo, 0, 0, 1, 2)
            self._tb_grid.addWidget(self._team_name_input, 0, 2, 1, 2)
            self._tb_grid.addWidget(self._save_btn, 1, 0)
            self._tb_grid.addWidget(self._new_btn, 1, 1)
            self._tb_grid.addWidget(self._del_btn, 1, 2)
            self._tb_grid.addWidget(self._showdown_btn, 2, 0, 1, 2)
            self._tb_grid.addWidget(self._suggest_btn, 2, 2, 1, 2)
            for c in range(4):
                self._tb_grid.setColumnStretch(c, 1)
        else:
            self._tb_grid.addWidget(self._saved_combo, 0, 0)
            self._tb_grid.addWidget(self._team_name_input, 0, 1)
            self._tb_grid.addWidget(self._save_btn, 0, 2)
            self._tb_grid.addWidget(self._new_btn, 0, 3)
            self._tb_grid.addWidget(self._del_btn, 0, 4)
            self._tb_grid.addWidget(self._showdown_btn, 0, 6)
            self._tb_grid.addWidget(self._suggest_btn, 0, 7)
            self._tb_grid.setColumnStretch(5, 1)

    def _layout_slots_grid(self, compact: bool) -> None:
        while self._slots_grid.count():
            self._slots_grid.takeAt(0)
        cols = 2 if compact else 3
        for c in range(3):
            self._slots_grid.setColumnStretch(c, 1 if c < cols else 0)
        for idx, card in enumerate(self._slot_cards):
            self._slots_grid.addWidget(card, idx // cols, idx % cols)

    def set_compact_mode(self, compact: bool) -> None:
        self._layout_toolbar(compact)
        self._layout_slots_grid(compact)

    def add_member_to_next_slot(self, member: TeamMember) -> None:
        """Insert a fully hydrated TeamMember (e.g. from Progreso de Captura) into the first open slot."""
        for idx in range(6):
            if self._slots[idx] is None:
                member.slot_index = idx
                self._slots[idx] = member
                self._slot_cards[idx].set_member(member)
                self._reanalyze()
                self._ctrl.status_message.emit(
                    tr("team_added_build_msg", name=member.pokemon.display_name, slot=idx + 1)
                )
                return
        self._ctrl.status_message.emit(tr("team_full_msg"))

    def add_pokemon_to_next_slot(self, pokemon: PokemonForm, ability: AbilityInfo | None = None) -> None:
        """Add Pokémon from Pokédex detail view into the first open slot."""
        for idx in range(6):
            if self._slots[idx] is None:
                member = TeamMember(
                    slot_index=idx,
                    pokemon=pokemon,
                    active_ability=ability or pokemon.ability1,
                )
                self._slots[idx] = member
                self._slot_cards[idx].set_member(member)
                self._reanalyze()
                self._ctrl.status_message.emit(
                    tr("team_added_msg", name=pokemon.display_name, slot=idx + 1)
                )
                return
        self._ctrl.status_message.emit(tr("team_full_msg"))

    def _active_members(self) -> list[TeamMember]:
        return [m for m in self._slots if m is not None]

    def _pick_for_slot(self, slot_idx: int) -> None:
        items = self._ctrl.repo.list_pokemon(
            self._ctrl.active_game.id,
            regional_only=False,
            include_alt_forms=True,
            profile_id=self._ctrl.active_profile_id,
        )
        dlg = _PokemonPickerDialog(
            items,
            self,
            sprites=self._ctrl.sprites,
            generation_id=self._ctrl.active_game.generation_id,
        )
        if dlg.exec() == QDialog.Accepted and dlg.selected_pokemon is not None:
            mon = dlg.selected_pokemon
            hydrated = self._ctrl.repo.build_team_member_from_tracker(
                mon.form_id,
                self._ctrl.active_game.id,
                slot_index=slot_idx,
                profile_id=self._ctrl.active_profile_id,
            )
            member = hydrated or TeamMember(slot_index=slot_idx, pokemon=mon, active_ability=mon.ability1)
            self._slots[slot_idx] = member
            self._slot_cards[slot_idx].set_member(member)
            self._reanalyze()

    def _remove_slot(self, slot_idx: int) -> None:
        self._slots[slot_idx] = None
        self._slot_cards[slot_idx].set_member(None)
        self._reanalyze()

    def _clear_team(self) -> None:
        self._current_team_id = None
        self._team_name_input.setText(tr("team_new_name"))
        for idx in range(6):
            self._slots[idx] = None
            self._slot_cards[idx].set_member(None)
        self._reanalyze()

    def _on_game_changed(self, _game: GameContext) -> None:
        self._clear_team()
        self._refresh_saved_teams_combo()

    def _refresh_saved_teams_combo(self) -> None:
        self._saved_combo.blockSignals(True)
        self._saved_combo.clear()
        self._saved_combo.addItem(tr("team_saved_combo"), None)
        for team in self._ctrl.repo.list_teams(self._ctrl.active_game.id):
            self._saved_combo.addItem(team.team_name, team)
        self._saved_combo.blockSignals(False)

    def _on_saved_team_selected(self, idx: int) -> None:
        if idx <= 0:
            return
        saved = self._saved_combo.itemData(idx)
        if saved is None:
            return
        self._current_team_id = saved.team_id
        self._team_name_input.setText(saved.team_name)
        game = self._ctrl.active_game
        all_moves = {m.id: m for m in self._ctrl.repo.list_moves(game.generation_id)}
        all_natures = {n.id: n for n in self._ctrl.repo.list_natures()}
        all_abilities = {a.id: a for a in self._ctrl.repo.list_abilities(game.generation_id)}

        for i in range(6):
            self._slots[i] = None
            self._slot_cards[i].set_member(None)

        for slot_idx, slot_dict in enumerate(saved.slots[:6]):
            fid = slot_dict.get("form_id")
            if not fid:
                continue
            mon = self._ctrl.repo.get_pokemon_form(int(fid), game.id)
            if not mon:
                continue
            ab = all_abilities.get(slot_dict.get("ability_id")) if game.has_abilities else None
            nat = all_natures.get(slot_dict.get("nature_id"))
            moves = [all_moves[mid] for mid in slot_dict.get("move_ids", []) if mid in all_moves][:4]
            member = TeamMember(
                slot_index=slot_idx,
                pokemon=mon,
                active_ability=ab or mon.ability1,
                nature=nat,
                moves=moves,
                item=slot_dict.get("item", ""),
            )
            self._slots[slot_idx] = member
            self._slot_cards[slot_idx].set_member(member)
        self._reanalyze()

    def _save_current_team(self) -> None:
        members = self._active_members()
        if not members:
            self._ctrl.status_message.emit("Añade al menos un Pokémon antes de guardar.")
            return
        payload = [
            {
                "form_id": m.pokemon.form_id,
                "ability_id": m.active_ability.id if m.active_ability else None,
                "nature_id": m.nature.id if m.nature else None,
                "move_ids": [mv.id for mv in m.moves[:4]],
                "item": m.item,
            }
            for m in members
        ]
        name = self._team_name_input.text().strip() or "Equipo sin nombre"
        self._current_team_id = self._ctrl.repo.save_team(
            self._ctrl.active_game.id, name, payload, team_id=self._current_team_id
        )
        self._refresh_saved_teams_combo()
        self._ctrl.status_message.emit(f"Equipo «{name}» guardado localmente.")

    def _delete_current_team(self) -> None:
        if self._current_team_id is None:
            return
        self._ctrl.repo.delete_team(self._current_team_id)
        self._clear_team()
        self._refresh_saved_teams_combo()
        self._ctrl.status_message.emit("Equipo eliminado.")

    def _open_showdown_dialog(self) -> None:
        game = self._ctrl.active_game
        exported = export_showdown(self._active_members(), has_abilities=game.has_abilities)
        dlg = _ShowdownDialog(exported, self)
        if dlg.exec() == QDialog.Accepted and dlg.imported_text is not None:
            parsed, warnings = import_showdown(dlg.imported_text, self._ctrl.repo, game.id)
            for idx in range(6):
                member = parsed[idx] if idx < len(parsed) else None
                self._slots[idx] = member
                self._slot_cards[idx].set_member(member)
            self._reanalyze()
            if warnings:
                QMessageBox.information(
                    self,
                    "Aviso de importación histórica",
                    "\n".join(warnings),
                )
            else:
                self._ctrl.status_message.emit(f"Importados {len(parsed)} integrantes desde Showdown.")

    def _reanalyze(self) -> None:
        game = self._ctrl.active_game
        members = self._active_members()
        analyzer = TeamAnalyzer(game, self._ctrl.active_type_engine)
        threats = self._ctrl.repo.get_top_speed_threats(game.id, limit=8)
        report = analyzer.analyze(members, speed_benchmarks=threats)

        # Update role labels on cards
        member_idx = 0
        for slot in self._slots:
            if slot is not None:
                self._slot_cards[slot.slot_index].set_role_text(report.member_roles[member_idx])
                member_idx += 1

        self._score_lbl.setText(tr("team_balance", score=report.balance_score))

        # Alerts & Warnings
        while self._alerts_box.count():
            it = self._alerts_box.takeAt(0)
            if it and it.widget():
                w = it.widget()
                w.hide()
                w.setParent(None)
                w.deleteLater()

        for msg in report.critical_alerts[:4]:
            box = QFrame()
            box.setProperty("surface", "alertCritical")
            bl = QHBoxLayout(box)
            bl.setContentsMargins(10, 6, 10, 6)
            lbl = QLabel(f"⚠ {msg}")
            lbl.setWordWrap(True)
            lbl.setStyleSheet("color: #fca5a5; font-weight: 600;")
            bl.addWidget(lbl)
            self._alerts_box.addWidget(box)

        for msg in report.warnings[:3]:
            box = QFrame()
            box.setProperty("surface", "alertWarn")
            bl = QHBoxLayout(box)
            bl.setContentsMargins(10, 6, 10, 6)
            lbl = QLabel(f"• {msg}")
            lbl.setWordWrap(True)
            lbl.setStyleSheet("color: #fcd34d;")
            bl.addWidget(lbl)
            self._alerts_box.addWidget(box)

        # Defensive Matrix Table
        headers = [tr("col_type")] + [m.pokemon.display_name for m in members] + [
            tr("team_col_weak"), tr("team_col_res"), tr("team_col_imm")
        ]
        self._matrix_table.setColumnCount(len(headers))
        self._matrix_table.setHorizontalHeaderLabels(headers)
        self._matrix_table.setRowCount(len(report.active_types))

        mh = self._matrix_table.horizontalHeader()
        mh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        for col in range(1, len(headers)):
            mh.setSectionResizeMode(col, QHeaderView.Stretch)

        for r, atk_type in enumerate(report.active_types):
            t_item = QTableWidgetItem(atk_type.name)
            t_item.setForeground(QColor(atk_type.color_hex))
            self._matrix_table.setItem(r, 0, t_item)

            for c, m_map in enumerate(report.defensive_matrix, start=1):
                mult = m_map.get(atk_type, 1.0)
                if mult == 0.0:
                    txt, fg, bg = "0x", "#93c5fd", "#172554"
                elif mult >= 4.0:
                    txt, fg, bg = "4x", "#fecaca", "#7f1d1d"
                elif mult > 1.0:
                    txt, fg, bg = f"{mult:g}x", "#fca5a5", "#451418"
                elif mult <= 0.25:
                    txt, fg, bg = "¼x", "#86efac", "#14532d"
                elif mult < 1.0:
                    txt, fg, bg = "½x", "#bbf7d0", "#132e1e"
                else:
                    txt, fg, bg = "1x", "#6b7280", None
                cell = QTableWidgetItem(txt)
                cell.setTextAlignment(Qt.AlignCenter)
                cell.setForeground(QColor(fg))
                if bg:
                    cell.setBackground(QColor(bg))
                self._matrix_table.setItem(r, c, cell)

            w_cnt = report.weak_counts[atk_type]
            r_cnt = report.resist_counts[atk_type]
            i_cnt = report.immune_counts[atk_type]

            base_col = len(members) + 1
            for offset, val, col_hex in (
                (0, w_cnt, "#f87171" if w_cnt >= 3 else ("#fca5a5" if w_cnt > 0 else "#6b7280")),
                (1, r_cnt, "#4ade80" if r_cnt > 0 else "#6b7280"),
                (2, i_cnt, "#60a5fa" if i_cnt > 0 else "#6b7280"),
            ):
                it = QTableWidgetItem(str(val))
                it.setTextAlignment(Qt.AlignCenter)
                it.setForeground(QColor(col_hex))
                self._matrix_table.setItem(r, base_col + offset, it)

        # Offensive Coverage & Split
        split_rule = (
            tr("team_split_modern")
            if game.has_physical_special_split
            else tr("team_split_classic", roman=game.roman_generation)
        )
        self._split_summary.setText(
            tr(
                "team_offense_summary",
                rule=split_rule,
                phys=report.physical_attackers,
                spec=report.special_attackers,
                mixed=report.mixed_attackers,
                cov=len(report.covered_types),
                total=len(report.active_types),
            )
        )
        self._covered_flow.clear()
        for t in report.covered_types:
            self._covered_flow.addWidget(TypeBadge(t, compact=True))
        self._uncovered_flow.clear()
        if not report.uncovered_types:
            ok = QLabel(tr("team_full_cov"))
            ok.setStyleSheet("color: #4ade80; font-weight: 600;")
            self._uncovered_flow.addWidget(ok)
        else:
            for t in report.uncovered_types:
                self._uncovered_flow.addWidget(TypeBadge(t, compact=True))

        # Speed Tiers
        self._speed_table.setRowCount(len(report.speed_tiers))
        for r, entry in enumerate(report.speed_tiers):
            name_it = QTableWidgetItem(entry.name)
            base_it = QTableWidgetItem(str(entry.base_speed))
            eff_it = QTableWidgetItem(str(entry.effective_speed))
            note_it = QTableWidgetItem(entry.note)
            if entry.is_team_member:
                for it in (name_it, base_it, eff_it, note_it):
                    it.setBackground(QColor("#2a1418"))
                    it.setForeground(QColor("#fca5a5"))
            self._speed_table.setItem(r, 0, name_it)
            self._speed_table.setItem(r, 1, base_it)
            self._speed_table.setItem(r, 2, eff_it)
            self._speed_table.setItem(r, 3, note_it)

    def _run_recommender(self) -> None:
        recommender = TeamRecommender(self._ctrl.repo, self._ctrl.active_game.id)
        recs = recommender.recommend(self._active_members(), regional_only=True, limit=6)
        self._render_recommendations(recs)
        self._analysis_tabs.setCurrentIndex(3)

    def _render_recommendations(self, recs: list[Recommendation]) -> None:
        while self._rec_lay.count():
            it = self._rec_lay.takeAt(0)
            if it and it.widget():
                w = it.widget()
                w.hide()
                w.setParent(None)
                w.deleteLater()

        if not recs:
            lbl = QLabel(tr("team_no_recs"))
            lbl.setProperty("role", "muted")
            self._rec_lay.addWidget(lbl)
            self._rec_lay.addStretch()
            return

        game = self._ctrl.active_game
        for rec in recs:
            card = QFrame()
            card.setProperty("surface", "card")
            cl = QHBoxLayout(card)
            cl.setContentsMargins(10, 8, 10, 8)
            cl.setSpacing(10)

            sp = QLabel()
            sp.setFixedSize(48, 48)
            sp.setPixmap(
                self._ctrl.sprites.get_pixmap(
                    rec.pokemon.sprite_path,
                    size=44,
                    form_id=rec.pokemon.form_id,
                    generation_id=game.generation_id,
                    fallback_name=rec.pokemon.name,
                    accent_hex=rec.pokemon.type1.color_hex,
                )
            )
            cl.addWidget(sp)

            info = QVBoxLayout()
            info.setSpacing(3)
            head_row = QHBoxLayout()
            n_lbl = QLabel(rec.pokemon.labeled_name)
            f = n_lbl.font()
            f.setBold(True)
            n_lbl.setFont(f)
            head_row.addWidget(n_lbl)
            for t in rec.pokemon.types:
                head_row.addWidget(TypeBadge(t, compact=True))
            if rec.suggested_ability:
                ab_lbl = QLabel(f"• {rec.suggested_ability.name}")
                ab_lbl.setProperty("role", "muted")
                head_row.addWidget(ab_lbl)
            head_row.addStretch()
            info.addLayout(head_row)

            reasons_lbl = QLabel("  •  ".join(rec.reasons))
            reasons_lbl.setWordWrap(True)
            reasons_lbl.setProperty("role", "muted")
            info.addWidget(reasons_lbl)
            cl.addLayout(info, stretch=1)

            add_btn = QPushButton(tr("team_add_btn"))
            add_btn.setProperty("variant", "primary")
            add_btn.setCursor(Qt.PointingHandCursor)
            add_btn.clicked.connect(
                lambda _c=False, p=rec.pokemon, ab=rec.suggested_ability: self.add_pokemon_to_next_slot(p, ab)
            )
            cl.addWidget(add_btn)
            self._rec_lay.addWidget(card)

        self._rec_lay.addStretch()
