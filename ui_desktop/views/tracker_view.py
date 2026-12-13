"""Fast virtualized Capture Progress Tracker with Custom Playthrough/HackROM Profiles (zero visible IDs)."""

from __future__ import annotations

from ui_desktop.qt_compat import QAbstractTableModel, QModelIndex, Qt, QTimer, Signal
from ui_desktop.qt_compat import QColor
from ui_desktop.qt_compat import (
    QAbstractItemView,
    QCheckBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from core import ALL_GAMES_ID
from core.i18n import tr
from core.models import MoveInfo, PokemonForm, TrackerProfile
from ui_desktop.app_state import AppController
from ui_desktop.widgets.controls import NoWheelComboBox, NoWheelSpinBox, SearchableComboBox
from ui_desktop.widgets.ds_list_delegate import (
    DS_POKEMON_ROLE,
    DsSpeciesCellDelegate,
    DsTypesCellDelegate,
)
from ui_desktop.widgets.type_badge import TypeBadge


class _TrackerTableModel(QAbstractTableModel):
    """Virtualized O(1) table model — handles 1,025+ rows instantaneously with zero UI freeze."""

    check_toggled = Signal(int, int, bool)  # form_id, column(2=caught, 3=shiny), checked

    HEADER_KEYS = [
        "tracker_col_species",
        "tracker_col_types",
        "tracker_col_caught",
        "tracker_col_shiny",
        "tracker_col_lvl",
        "tracker_col_nature",
        "tracker_col_build",
    ]

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._items: list[PokemonForm] = []
        self._natures_by_id: dict[int, str] = {}
        self._row_by_form_id: dict[int, int] = {}

    def set_data_rows(self, items: list[PokemonForm], natures_by_id: dict[int, str]) -> None:
        self.beginResetModel()
        self._items = list(items)
        self._natures_by_id = natures_by_id
        self._row_by_form_id = {m.form_id: idx for idx, m in enumerate(self._items)}
        self.endResetModel()

    def item_at(self, row: int) -> PokemonForm | None:
        if 0 <= row < len(self._items):
            return self._items[row]
        return None

    def row_for_form_id(self, form_id: int) -> int:
        return self._row_by_form_id.get(form_id, -1)

    def update_row(self, updated: PokemonForm) -> None:
        row = self._row_by_form_id.get(updated.form_id)
        if row is None:
            return
        self._items[row] = updated
        self.dataChanged.emit(self.index(row, 0), self.index(row, len(self.HEADER_KEYS) - 1))

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._items)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self.HEADER_KEYS)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole):  # noqa: N802
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return tr(self.HEADER_KEYS[section])
        return None

    def flags(self, index: QModelIndex) -> Qt.ItemFlag:
        if not index.isValid():
            return Qt.NoItemFlags
        base = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        if index.column() in (2, 3):
            return base | Qt.ItemIsUserCheckable
        return base

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._items)):
            return None
        mon = self._items[index.row()]
        col = index.column()

        if role == DS_POKEMON_ROLE:
            return mon

        if role == Qt.CheckStateRole:
            if col == 2:
                return Qt.Checked if mon.caught else Qt.Unchecked
            if col == 3:
                return Qt.Checked if mon.shiny_caught else Qt.Unchecked
            return None

        if role == Qt.ForegroundRole:
            if col == 1:
                return QColor(mon.type1.color_hex)
            if col == 2:
                return QColor("#4ade80" if mon.caught else "#6b7280")
            if col == 3:
                return QColor("#facc15" if mon.shiny_caught else "#6b7280")
            return None

        if role == Qt.DisplayRole:
            if col == 0:
                return mon.labeled_name
            if col == 1:
                return " / ".join(t.name for t in mon.types)
            if col == 2:
                return tr("tracker_yes") if mon.caught else tr("tracker_no")
            if col == 3:
                return "★" if mon.shiny_caught else "—"
            if col == 4:
                return str(mon.caught_level) if mon.caught else "—"
            if col == 5:
                return self._natures_by_id.get(mon.caught_nature_id, "—") if mon.caught_nature_id else "—"
            if col == 6:
                parts = []
                if mon.nickname:
                    parts.append(f"«{mon.nickname}»")
                if mon.caught_move_ids:
                    parts.append(f"{len(mon.caught_move_ids)} mov.")
                if mon.caught_item:
                    parts.append(mon.caught_item)
                return " · ".join(parts) or "—"

        return None

    def setData(self, index: QModelIndex, value, role: int = Qt.EditRole) -> bool:  # noqa: N802
        if not index.isValid() or role != Qt.CheckStateRole:
            return False
        col = index.column()
        if col not in (2, 3):
            return False
        mon = self._items[index.row()]
        checked = value == Qt.Checked or value == getattr(Qt.Checked, "value", Qt.Checked)
        self.check_toggled.emit(mon.form_id, col, bool(checked))
        return True


class TrackerView(QWidget):
    """Customizable playthrough / HackROM progress tracker + full captured Pokémon build editor."""

    def __init__(self, controller: AppController, parent=None) -> None:
        super().__init__(parent)
        self._ctrl = controller
        self._selected: PokemonForm | None = None
        self._loaded_once = False
        self._compact = False
        self._compact_showing_editor = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        # ---- Panel 1: Custom Playthrough / Profile Manager + Summary ----
        header_panel = QFrame()
        header_panel.setProperty("surface", "panel")
        hl = QVBoxLayout(header_panel)
        hl.setContentsMargins(16, 12, 16, 12)
        hl.setSpacing(10)

        # Custom profile selector & editor (adaptive 1-row wide / 2-row compact)
        self._prof_grid = QGridLayout()
        self._prof_grid.setHorizontalSpacing(8)
        self._prof_grid.setVerticalSpacing(6)

        self._prof_lbl = QLabel(tr("tracker_profile_lbl"))
        self._prof_lbl.setProperty("role", "sectionTitle")

        self._profile_combo = NoWheelComboBox()
        self._profile_combo.setMinimumWidth(150)
        self._profile_combo.currentIndexChanged.connect(self._on_profile_selected)

        self._profile_name_edit = QLineEdit()
        self._profile_name_edit.setPlaceholderText(tr("tracker_name_ph"))
        self._profile_name_edit.setMinimumWidth(150)

        self._base_game_combo = SearchableComboBox(tr("tracker_base_gen_ph"))
        self._base_game_combo.setMinimumWidth(170)
        self._base_game_combo.setToolTip(tr("tracker_base_gen_tip"))

        self._rename_btn = QPushButton(tr("tracker_save_prof"))
        self._rename_btn.setCursor(Qt.PointingHandCursor)
        self._rename_btn.clicked.connect(self._on_save_profile_meta)

        self._new_prof_btn = QPushButton(tr("tracker_new_prof"))
        self._new_prof_btn.setProperty("variant", "primary")
        self._new_prof_btn.setCursor(Qt.PointingHandCursor)
        self._new_prof_btn.clicked.connect(self._on_create_profile)

        self._del_prof_btn = QPushButton(tr("btn_delete"))
        self._del_prof_btn.setCursor(Qt.PointingHandCursor)
        self._del_prof_btn.clicked.connect(self._on_delete_profile)

        self._layout_profile_bar(compact=False)
        hl.addLayout(self._prof_grid)

        # Summary metric cards
        cards_row = QHBoxLayout()
        cards_row.setSpacing(10)
        self._stat_labels: dict[str, QLabel] = {}
        self._stat_title_labels: dict[str, QLabel] = {}
        for key, tr_key, color in (
            ("caught", "tracker_stat_caught", "#22c55e"),
            ("missing", "tracker_stat_missing", "#f87171"),
            ("shiny", "tracker_stat_shiny", "#facc15"),
            ("pct", "tracker_stat_pct", "#f3f4f6"),
        ):
            card = QFrame()
            card.setProperty("surface", "card")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(12, 6, 12, 6)
            tl = QLabel(tr(tr_key))
            tl.setProperty("role", "muted")
            vl = QLabel("0")
            vl.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {color};")
            cl.addWidget(tl)
            cl.addWidget(vl)
            self._stat_title_labels[key] = tl
            self._stat_labels[key] = vl
            cards_row.addWidget(card, stretch=1)
        hl.addLayout(cards_row)

        self._progress = QProgressBar()
        self._progress.setFixedHeight(8)
        self._progress.setTextVisible(False)
        hl.addWidget(self._progress)
        root.addWidget(header_panel)

        # ---- Main Adaptive Split: DS-Style Virtualized Table + Scrollable Build Editor ----
        self._main_row = QHBoxLayout()
        self._main_row.setContentsMargins(0, 0, 0, 0)
        self._main_row.setSpacing(12)

        self._table_panel = QFrame()
        self._table_panel.setProperty("surface", "panel")
        tl = QVBoxLayout(self._table_panel)
        tl.setContentsMargins(14, 12, 14, 12)
        tl.setSpacing(8)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(8)
        self._search = QLineEdit()
        self._search.setPlaceholderText(tr("tracker_search_ph"))
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(lambda _t: self._search_timer.start())
        filter_row.addWidget(self._search, stretch=2)

        self._status_combo = NoWheelComboBox()
        self._status_combo.addItem(tr("tracker_status_all"), "all")
        self._status_combo.addItem(tr("tracker_stat_caught"), "caught")
        self._status_combo.addItem(tr("tracker_stat_missing"), "missing")
        self._status_combo.addItem(tr("tracker_stat_shiny"), "shiny")
        self._status_combo.currentIndexChanged.connect(self.refresh)
        filter_row.addWidget(self._status_combo, stretch=1)

        self._open_editor_btn = QPushButton(tr("tracker_edit_btn"))
        self._open_editor_btn.setProperty("variant", "primary")
        self._open_editor_btn.setCursor(Qt.PointingHandCursor)
        self._open_editor_btn.clicked.connect(self.show_editor_in_compact)
        self._open_editor_btn.hide()
        filter_row.addWidget(self._open_editor_btn)
        tl.addLayout(filter_row)

        self._model = _TrackerTableModel(self)
        self._model.check_toggled.connect(self._on_model_check_toggled)

        self._table = QTableView()
        self._table.setModel(self._model)
        self._table.verticalHeader().setVisible(False)
        self._table.verticalHeader().setDefaultSectionSize(46)
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SingleSelection)
        self._table.setAlternatingRowColors(True)
        self._table.setWordWrap(False)
        self._species_delegate = DsSpeciesCellDelegate(
            self._ctrl.sprites, generation_id=self._ctrl.active_game.generation_id, parent=self._table
        )
        self._types_delegate = DsTypesCellDelegate(parent=self._table)
        self._table.setItemDelegateForColumn(0, self._species_delegate)
        self._table.setItemDelegateForColumn(1, self._types_delegate)
        th = self._table.horizontalHeader()
        th.setSectionResizeMode(0, QHeaderView.Interactive)
        self._table.setColumnWidth(0, 235)
        th.setSectionResizeMode(1, QHeaderView.Interactive)
        self._table.setColumnWidth(1, 132)
        th.setSectionResizeMode(2, QHeaderView.Fixed)
        self._table.setColumnWidth(2, 56)
        th.setSectionResizeMode(3, QHeaderView.Fixed)
        self._table.setColumnWidth(3, 54)
        th.setSectionResizeMode(4, QHeaderView.Fixed)
        self._table.setColumnWidth(4, 42)
        th.setSectionResizeMode(5, QHeaderView.Interactive)
        self._table.setColumnWidth(5, 92)
        th.setSectionResizeMode(6, QHeaderView.Stretch)
        self._table.selectionModel().currentRowChanged.connect(self._on_current_row_changed)
        self._table.doubleClicked.connect(lambda _idx: self.show_editor_in_compact())
        tl.addWidget(self._table, stretch=1)
        self._main_row.addWidget(self._table_panel, stretch=1)

        # Right / Full-area Scrollable Build Editor
        self._editor_panel = QFrame()
        self._editor_panel.setProperty("surface", "panel")
        self._editor_panel.setFixedWidth(430)
        ep_outer = QVBoxLayout(self._editor_panel)
        ep_outer.setContentsMargins(14, 12, 14, 12)
        ep_outer.setSpacing(10)

        self._back_to_list_btn = QPushButton(tr("tracker_back_list"))
        self._back_to_list_btn.setCursor(Qt.PointingHandCursor)
        self._back_to_list_btn.clicked.connect(self.show_table_in_compact)
        self._back_to_list_btn.hide()
        ep_outer.addWidget(self._back_to_list_btn, alignment=Qt.AlignLeft)

        self._ep_title = QLabel(tr("tracker_editor_title"))
        self._ep_title.setProperty("role", "sectionTitle")
        ep_outer.addWidget(self._ep_title)

        ep_scroll = QScrollArea()
        ep_scroll.setWidgetResizable(True)
        ep_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        ep_body = QWidget()
        el = QVBoxLayout(ep_body)
        el.setContentsMargins(0, 2, 6, 8)
        el.setSpacing(10)

        sel_row = QHBoxLayout()
        sel_row.setSpacing(10)
        self._ed_sprite = QLabel()
        self._ed_sprite.setFixedSize(72, 72)
        self._ed_sprite.setAlignment(Qt.AlignCenter)
        sel_row.addWidget(self._ed_sprite)

        sel_meta = QVBoxLayout()
        sel_meta.setSpacing(4)
        self._ed_name = QLabel(tr("tracker_select_prompt"))
        self._ed_name.setProperty("role", "detailName")
        self._ed_name.setWordWrap(True)
        self._ed_types = QHBoxLayout()
        self._ed_types.setSpacing(5)
        sel_meta.addWidget(self._ed_name)
        sel_meta.addLayout(self._ed_types)
        sel_row.addLayout(sel_meta, stretch=1)
        el.addLayout(sel_row)

        chk_row = QHBoxLayout()
        self._ed_caught = QCheckBox(tr("tracker_chk_caught"))
        self._ed_shiny = QCheckBox(tr("tracker_stat_shiny"))
        self._ed_shiny.toggled.connect(self._on_ed_shiny_toggled)
        chk_row.addWidget(self._ed_caught)
        chk_row.addWidget(self._ed_shiny)
        chk_row.addStretch()
        el.addLayout(chk_row)

        form = QFormLayout()
        form.setSpacing(8)
        form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self._form_labels: dict[str, QLabel] = {}

        def _add_form_row(key: str, text: str, widget: QWidget) -> None:
            lbl = QLabel(text)
            self._form_labels[key] = lbl
            form.addRow(lbl, widget)

        self._ed_nick = QLineEdit()
        self._ed_nick.setPlaceholderText(tr("nickname_placeholder"))
        _add_form_row("nick", tr("tracker_form_nick"), self._ed_nick)

        self._ed_level = NoWheelSpinBox()
        self._ed_level.setRange(1, 100)
        self._ed_level.setValue(50)
        _add_form_row("level", tr("tracker_form_level"), self._ed_level)

        self._ed_ability = NoWheelComboBox()
        _add_form_row("ability", tr("tracker_form_ability"), self._ed_ability)

        self._ed_nature = SearchableComboBox(tr("tracker_search_nat"))
        _add_form_row("nature", tr("tracker_form_nature"), self._ed_nature)

        self._ed_item = QLineEdit()
        self._ed_item.setPlaceholderText(tr("tracker_item_ph"))
        _add_form_row("item", tr("tracker_form_item"), self._ed_item)

        self._ed_moves: list[SearchableComboBox] = []
        for idx in range(4):
            cb = SearchableComboBox(tr("tracker_search_move", n=idx + 1))
            self._ed_moves.append(cb)
            _add_form_row(f"move_{idx}", tr("tracker_form_move", n=idx + 1), cb)

        self._ed_notes = QLineEdit()
        self._ed_notes.setPlaceholderText(tr("tracker_notes_ph"))
        _add_form_row("notes", tr("tracker_form_notes"), self._ed_notes)

        el.addLayout(form)
        el.addStretch()
        ep_scroll.setWidget(ep_body)
        ep_outer.addWidget(ep_scroll, stretch=1)

        self._save_ed_btn = QPushButton(tr("tracker_save_cfg"))
        self._save_ed_btn.setProperty("variant", "primary")
        self._save_ed_btn.setCursor(Qt.PointingHandCursor)
        self._save_ed_btn.clicked.connect(self._save_editor)
        ep_outer.addWidget(self._save_ed_btn)

        send_row = QHBoxLayout()
        send_row.setSpacing(8)
        self._to_team_btn = QPushButton(tr("tracker_send_team"))
        self._to_team_btn.setCursor(Qt.PointingHandCursor)
        self._to_team_btn.clicked.connect(self._send_to_team)
        send_row.addWidget(self._to_team_btn, stretch=1)

        self._to_cmp_btn = QPushButton(tr("tracker_compare_btn"))
        self._to_cmp_btn.setCursor(Qt.PointingHandCursor)
        self._to_cmp_btn.clicked.connect(self._send_to_compare)
        send_row.addWidget(self._to_cmp_btn, stretch=1)
        ep_outer.addLayout(send_row)

        self._main_row.addWidget(self._editor_panel, stretch=0)
        root.addLayout(self._main_row, stretch=1)

        # Debounced search timer
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(180)
        self._search_timer.timeout.connect(self.refresh)

        self._populate_base_games()
        self._sync_profile_controls()

        self._ctrl.profile_changed.connect(self._on_profile_changed)
        self._ctrl.tracker_updated.connect(self._on_tracker_updated_external)
        self._ctrl.sprites.sprite_loaded.connect(self._on_sprite_loaded)
        self._ctrl.language_changed.connect(self.retranslate_ui)

    def retranslate_ui(self, _lang: str = "") -> None:
        self._prof_lbl.setText(tr("tracker_profile_lbl"))
        self._profile_name_edit.setPlaceholderText(tr("tracker_name_ph"))
        self._base_game_combo.setToolTip(tr("tracker_base_gen_tip"))
        self._rename_btn.setText(tr("tracker_save_prof"))
        self._new_prof_btn.setText(tr("tracker_new_prof"))
        self._del_prof_btn.setText(tr("btn_delete"))
        for key, tr_key in (
            ("caught", "tracker_stat_caught"),
            ("missing", "tracker_stat_missing"),
            ("shiny", "tracker_stat_shiny"),
            ("pct", "tracker_stat_pct"),
        ):
            self._stat_title_labels[key].setText(tr(tr_key))
        self._search.setPlaceholderText(tr("tracker_search_ph"))
        self._status_combo.setItemText(0, tr("tracker_status_all"))
        self._status_combo.setItemText(1, tr("tracker_stat_caught"))
        self._status_combo.setItemText(2, tr("tracker_stat_missing"))
        self._status_combo.setItemText(3, tr("tracker_stat_shiny"))
        self._open_editor_btn.setText(tr("tracker_edit_btn"))
        self._back_to_list_btn.setText(tr("tracker_back_list"))
        self._ep_title.setText(tr("tracker_editor_title"))
        self._ed_caught.setText(tr("tracker_chk_caught"))
        self._ed_shiny.setText(tr("tracker_stat_shiny"))
        self._ed_nick.setPlaceholderText(tr("nickname_placeholder"))
        self._ed_item.setPlaceholderText(tr("tracker_item_ph"))
        self._ed_notes.setPlaceholderText(tr("tracker_notes_ph"))
        self._form_labels["nick"].setText(tr("tracker_form_nick"))
        self._form_labels["level"].setText(tr("tracker_form_level"))
        self._form_labels["ability"].setText(tr("tracker_form_ability"))
        self._form_labels["nature"].setText(tr("tracker_form_nature"))
        self._form_labels["item"].setText(tr("tracker_form_item"))
        for idx in range(4):
            self._form_labels[f"move_{idx}"].setText(tr("tracker_form_move", n=idx + 1))
        self._form_labels["notes"].setText(tr("tracker_form_notes"))
        self._save_ed_btn.setText(tr("tracker_save_cfg"))
        self._to_team_btn.setText(tr("tracker_send_team"))
        self._to_cmp_btn.setText(tr("tracker_compare_btn"))
        self._populate_base_games()
        self._sync_profile_controls()
        if self._loaded_once:
            self.refresh()

    def _layout_profile_bar(self, compact: bool) -> None:
        while self._prof_grid.count():
            self._prof_grid.takeAt(0)
        for c in range(7):
            self._prof_grid.setColumnStretch(c, 0)
        if compact:
            self._prof_grid.addWidget(self._prof_lbl, 0, 0)
            self._prof_grid.addWidget(self._profile_combo, 0, 1, 1, 2)
            self._prof_grid.addWidget(self._profile_name_edit, 1, 0, 1, 2)
            self._prof_grid.addWidget(self._base_game_combo, 1, 2)
            self._prof_grid.addWidget(self._rename_btn, 2, 0)
            self._prof_grid.addWidget(self._new_prof_btn, 2, 1)
            self._prof_grid.addWidget(self._del_prof_btn, 2, 2)
            for c in range(3):
                self._prof_grid.setColumnStretch(c, 1)
        else:
            self._prof_grid.addWidget(self._prof_lbl, 0, 0)
            self._prof_grid.addWidget(self._profile_combo, 0, 1)
            self._prof_grid.addWidget(self._profile_name_edit, 0, 2)
            self._prof_grid.addWidget(self._base_game_combo, 0, 3)
            self._prof_grid.addWidget(self._rename_btn, 0, 4)
            self._prof_grid.addWidget(self._new_prof_btn, 0, 5)
            self._prof_grid.addWidget(self._del_prof_btn, 0, 6)
            self._prof_grid.setColumnStretch(2, 1)

    def set_compact_mode(self, compact: bool) -> None:
        self._compact = compact
        self._layout_profile_bar(compact)
        self._open_editor_btn.setVisible(compact)
        self._back_to_list_btn.setVisible(compact)
        if compact:
            self._compact_showing_editor = False
            self._editor_panel.setMinimumWidth(0)
            self._editor_panel.setMaximumWidth(16777215)
            self._table_panel.show()
            self._editor_panel.hide()
            self._main_row.setStretchFactor(self._table_panel, 1)
            self._main_row.setStretchFactor(self._editor_panel, 1)
        else:
            self._compact_showing_editor = False
            self._editor_panel.setFixedWidth(430)
            self._table_panel.show()
            self._editor_panel.show()
            self._main_row.setStretchFactor(self._table_panel, 1)
            self._main_row.setStretchFactor(self._editor_panel, 0)

    def show_editor_in_compact(self) -> None:
        if self._compact:
            self._compact_showing_editor = True
            self._table_panel.hide()
            self._editor_panel.show()

    def show_table_in_compact(self) -> None:
        if self._compact and self._compact_showing_editor:
            self._compact_showing_editor = False
            self._editor_panel.hide()
            self._table_panel.show()

    def _effective_game_id(self) -> int:
        return self._ctrl.active_profile.base_game_id

    def _populate_base_games(self) -> None:
        self._base_game_combo.blockSignals(True)
        self._base_game_combo.clear()
        for g in self._ctrl.repo.list_generations(include_global=True):
            self._base_game_combo.addItem(g.name, g.id)
        self._base_game_combo.blockSignals(False)

    def _sync_profile_controls(self) -> None:
        profiles = self._ctrl.repo.list_tracker_profiles()
        active = self._ctrl.active_profile

        self._profile_combo.blockSignals(True)
        self._profile_combo.clear()
        sel_idx = 0
        for idx, prof in enumerate(profiles):
            self._profile_combo.addItem(prof.name, prof.profile_id)
            if prof.profile_id == active.profile_id:
                sel_idx = idx
        self._profile_combo.setCurrentIndex(sel_idx)
        self._profile_combo.blockSignals(False)

        self._profile_name_edit.setText(active.name)

        self._base_game_combo.blockSignals(True)
        bidx = self._base_game_combo.findData(active.base_game_id)
        if bidx >= 0:
            self._base_game_combo.setCurrentIndex(bidx)
        self._base_game_combo.blockSignals(False)

    def _on_profile_selected(self, idx: int) -> None:
        if idx < 0:
            return
        pid = self._profile_combo.itemData(idx)
        if pid is not None and int(pid) != self._ctrl.active_profile_id:
            self._ctrl.set_active_profile(int(pid))

    def _on_profile_changed(self, _prof: TrackerProfile) -> None:
        self._sync_profile_controls()
        if self.isVisible() or self._loaded_once:
            self.refresh()

    def _on_save_profile_meta(self) -> None:
        name = self._profile_name_edit.text().strip()
        base_gid = self._base_game_combo.currentData()
        self._ctrl.rename_active_profile(
            name=name or self._ctrl.active_profile.name,
            base_game_id=int(base_gid) if base_gid is not None else ALL_GAMES_ID,
        )

    def _on_create_profile(self) -> None:
        typed = self._profile_name_edit.text().strip()
        existing_names = {p.name.lower() for p in self._ctrl.repo.list_tracker_profiles()}
        if not typed or typed.lower() in existing_names:
            n = len(existing_names) + 1
            typed = f"Partida personalizada {n}"
        base_gid = self._base_game_combo.currentData()
        self._ctrl.create_profile(
            typed,
            base_game_id=int(base_gid) if base_gid is not None else ALL_GAMES_ID,
        )

    def _on_delete_profile(self) -> None:
        self._ctrl.delete_active_profile()

    def _update_summary_from_items(self, all_items: list[PokemonForm]) -> None:
        total = len(all_items)
        caught = sum(1 for m in all_items if m.caught)
        shiny = sum(1 for m in all_items if m.shiny_caught)
        pct = round((caught / max(1, total)) * 100.0, 1)
        self._stat_labels["caught"].setText(f"{caught} / {total}")
        self._stat_labels["missing"].setText(str(total - caught))
        self._stat_labels["shiny"].setText(str(shiny))
        self._stat_labels["pct"].setText(f"{pct:.1f}%")
        self._progress.setMaximum(max(1, total))
        self._progress.setValue(caught)

    def refresh(self) -> None:
        """Instant virtualized table refresh — single SQLite query, zero O(N²) widget churn."""
        self._loaded_once = True
        game_id = self._effective_game_id()
        pid = self._ctrl.active_profile_id
        selected_fid = self._selected.form_id if self._selected else None

        all_items = self._ctrl.repo.list_pokemon(
            game_id,
            regional_only=False,
            include_alt_forms=False,
            profile_id=pid,
        )
        self._update_summary_from_items(all_items)

        # Apply local search & status filter in memory (microseconds, zero extra DB round-trip!)
        q = self._search.text().strip().lower()
        status = self._status_combo.currentData() or "all"
        filtered: list[PokemonForm] = []
        for mon in all_items:
            if status == "caught" and not mon.caught:
                continue
            if status == "missing" and mon.caught:
                continue
            if status == "shiny" and not mon.shiny_caught:
                continue
            if q:
                hay = f"{mon.species_id} {mon.dex_number_str} {mon.display_name} {mon.type1.name} {mon.type2.name if mon.type2 else ''} {mon.nickname}".lower()
                if q not in hay:
                    continue
            filtered.append(mon)

        natures_by_id = {n.id: n.name for n in self._ctrl.repo.list_natures()}
        self._model.set_data_rows(filtered, natures_by_id)

        if filtered:
            target_row = self._model.row_for_form_id(selected_fid) if selected_fid is not None else 0
            if target_row < 0:
                target_row = 0
            idx = self._model.index(target_row, 0)
            self._table.setCurrentIndex(idx)
            self._load_editor(filtered[target_row])

    def _on_current_row_changed(self, current: QModelIndex, _prev: QModelIndex) -> None:
        if not current.isValid():
            return
        mon = self._model.item_at(current.row())
        if mon is not None:
            self._load_editor(mon)

    def _on_model_check_toggled(self, form_id: int, col: int, checked: bool) -> None:
        gid = self._effective_game_id()
        if col == 2:
            self._ctrl.toggle_caught(form_id, caught=checked, game_id=gid)
        else:
            self._ctrl.toggle_caught(form_id, caught=True if checked else None, shiny_caught=checked, game_id=gid)

    def _on_tracker_updated_external(self, form_id: int, _caught: bool, _shiny: bool) -> None:
        if not self._loaded_once:
            return
        gid = self._effective_game_id()
        updated = self._ctrl.repo.get_pokemon_form(form_id, gid, profile_id=self._ctrl.active_profile_id)
        if updated is not None:
            self._model.update_row(updated)
            if self._selected is not None and self._selected.form_id == form_id:
                self._selected = updated
                self._ed_caught.setChecked(updated.caught)
                self._ed_shiny.blockSignals(True)
                self._ed_shiny.setChecked(updated.shiny_caught)
                self._ed_shiny.blockSignals(False)
        # Update summary counts quickly
        summary = self._ctrl.repo.get_tracker_summary(
            gid, regional_only=False, profile_id=self._ctrl.active_profile_id
        )
        total = max(1, summary["total"])
        pct = round((summary["caught"] / total) * 100.0, 1)
        self._stat_labels["caught"].setText(f"{summary['caught']} / {summary['total']}")
        self._stat_labels["missing"].setText(str(summary["missing"]))
        self._stat_labels["shiny"].setText(str(summary["shiny"]))
        self._stat_labels["pct"].setText(f"{pct:.1f}%")
        self._progress.setMaximum(summary["total"] or 1)
        self._progress.setValue(summary["caught"])

    def _load_editor(self, mon: PokemonForm) -> None:
        self._selected = mon
        game = self._ctrl.repo.get_game(self._effective_game_id())
        self._ed_name.setText(mon.labeled_name)
        self._refresh_editor_sprite(mon, shiny=mon.shiny_caught)

        while self._ed_types.count():
            it = self._ed_types.takeAt(0)
            if it and it.widget():
                w = it.widget()
                w.hide()
                w.setParent(None)
                w.deleteLater()
        for t in mon.types:
            self._ed_types.addWidget(TypeBadge(t, compact=True))
        self._ed_types.addStretch()

        self._ed_caught.setChecked(mon.caught)
        self._ed_shiny.blockSignals(True)
        self._ed_shiny.setChecked(mon.shiny_caught)
        self._ed_shiny.blockSignals(False)
        self._ed_nick.setText(mon.nickname)
        self._ed_level.setValue(mon.caught_level)
        self._ed_item.setText(mon.caught_item)
        self._ed_notes.setText(mon.notes)

        # Abilities
        self._ed_ability.clear()
        if game.has_abilities and mon.all_abilities:
            self._ed_ability.setEnabled(True)
            sel_idx = 0
            hidden_suffix = f" ({tr('ability_hidden')})"
            for idx, (ab, is_hidden) in enumerate(mon.all_abilities):
                self._ed_ability.addItem(f"{ab.name}{hidden_suffix if is_hidden else ''}", ab.id)
                if mon.caught_ability_id == ab.id:
                    sel_idx = idx
            self._ed_ability.setCurrentIndex(sel_idx)
        else:
            self._ed_ability.setEnabled(False)
            self._ed_ability.addItem(tr("tracker_no_ab_gen"), None)

        # Natures
        self._ed_nature.blockSignals(True)
        self._ed_nature.clear()
        self._ed_nature.addItem(tr("tracker_undef"), None)
        sel_nat = 0
        for idx, nat in enumerate(self._ctrl.repo.list_natures(), start=1):
            self._ed_nature.addItem(f"{nat.name} ({nat.summary_es})", nat.id)
            if mon.caught_nature_id == nat.id:
                sel_nat = idx
        self._ed_nature.setCurrentIndex(sel_nat)
        self._ed_nature.blockSignals(False)

        # Moves from exact game learnset (or Gen 9 / all moves fallback for HackROMs in Global mode)
        learnset = self._ctrl.repo.get_learnset(mon.form_id, game.id)
        seen_ids: set[int] = set()
        unique_moves: list[MoveInfo] = []
        for entry in learnset:
            if entry.move.id not in seen_ids:
                seen_ids.add(entry.move.id)
                unique_moves.append(entry.move)
        if not unique_moves:
            unique_moves = self._ctrl.repo.list_moves(game.generation_id)
        unique_moves.sort(key=lambda m: (m.category == "status", -(m.power or 0), m.name))

        for slot_i, cb in enumerate(self._ed_moves):
            cb.blockSignals(True)
            cb.clear()
            cb.addItem(tr("tracker_move_opt", n=slot_i + 1), None)
            saved_mid = mon.caught_move_ids[slot_i] if slot_i < len(mon.caught_move_ids) else None
            sel_m = 0
            for m_idx, mv in enumerate(unique_moves, start=1):
                cb.addItem(f"{mv.name} ({mv.type_info.name})", mv.id)
                if saved_mid is not None and mv.id == saved_mid:
                    sel_m = m_idx
            cb.setCurrentIndex(sel_m)
            cb.blockSignals(False)

    def _refresh_editor_sprite(self, mon: PokemonForm, shiny: bool) -> None:
        game = self._ctrl.repo.get_game(self._effective_game_id())
        rel = mon.shiny_path if shiny else mon.sprite_path
        pm = self._ctrl.sprites.get_pixmap(
            rel,
            size=68,
            form_id=mon.form_id,
            generation_id=game.generation_id,
            shiny=shiny,
            fallback_name=mon.name,
            accent_hex=mon.type1.color_hex,
        )
        self._ed_sprite.setPixmap(pm)

    def _on_ed_shiny_toggled(self, checked: bool) -> None:
        if checked:
            self._ed_caught.setChecked(True)
        if self._selected is not None:
            self._refresh_editor_sprite(self._selected, shiny=checked)

    def _on_sprite_loaded(self, rel_path: str) -> None:
        self._table.viewport().update()
        if self._selected is not None and rel_path in (self._selected.sprite_path, self._selected.shiny_path):
            self._refresh_editor_sprite(self._selected, shiny=self._ed_shiny.isChecked())

    def _save_editor(self) -> None:
        if self._selected is None:
            return
        move_ids = [int(cb.currentData()) for cb in self._ed_moves if cb.currentData() is not None]
        is_shiny = self._ed_shiny.isChecked()
        is_caught = self._ed_caught.isChecked() or is_shiny or bool(move_ids) or bool(self._ed_nature.currentData())

        self._ctrl.save_tracker_build(
            self._selected.form_id,
            caught=is_caught,
            shiny_caught=is_shiny,
            nickname=self._ed_nick.text(),
            notes=self._ed_notes.text(),
            level=self._ed_level.value(),
            ability_id=self._ed_ability.currentData(),
            nature_id=self._ed_nature.currentData(),
            item=self._ed_item.text(),
            move_ids=move_ids,
            game_id=self._effective_game_id(),
        )

    def _send_to_team(self) -> None:
        if self._selected is None:
            return
        self._save_editor()
        member = self._ctrl.repo.build_team_member_from_tracker(
            self._selected.form_id,
            self._effective_game_id(),
            profile_id=self._ctrl.active_profile_id,
        )
        if member is not None:
            self._ctrl.request_add_member_to_team(member)

    def _send_to_compare(self) -> None:
        if self._selected is None:
            return
        self._save_editor()
        self._ctrl.request_compare(self._selected.species_id, self._effective_game_id())
