"""Secondary Encyclopedias View: Move Dex, Ability Dex, and Natures Table (zero visible IDs)."""

from __future__ import annotations

from ui_desktop.qt_compat import Qt
from ui_desktop.qt_compat import QColor
from ui_desktop.qt_compat import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.i18n import tr
from core.models import AbilityInfo, GameContext, MoveInfo
from ui_desktop.app_state import AppController


class EncyclopediaView(QWidget):
    """Integrated Move Dex, Ability Dex, and Natures reference respecting historical rules."""

    def __init__(self, controller: AppController, parent=None) -> None:
        super().__init__(parent)
        self._ctrl = controller
        self._moves: list[MoveInfo] = []
        self._abilities: list[AbilityInfo] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        panel = QFrame()
        panel.setProperty("surface", "panel")
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(16, 14, 16, 14)
        pl.setSpacing(10)

        self._header_lbl = QLabel("Enciclopedia Histórica")
        self._header_lbl.setProperty("role", "pageTitle")
        pl.addWidget(self._header_lbl)

        self._tabs = QTabWidget()
        self._tabs.addTab(self._build_moves_tab(), tr("tab_move_dex"))
        self._tabs.addTab(self._build_abilities_tab(), tr("tab_ability_dex"))
        self._tabs.addTab(self._build_natures_tab(), tr("tab_natures"))
        pl.addWidget(self._tabs, stretch=1)

        root.addWidget(panel, stretch=1)

        self._ctrl.game_changed.connect(self._on_game_changed)
        self._ctrl.language_changed.connect(self.retranslate_ui)
        self._reload_all()

    def _build_moves_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(8)

        filters = QHBoxLayout()
        self._move_search = QLineEdit()
        self._move_search.setPlaceholderText(tr("search_move_placeholder"))
        self._move_search.textChanged.connect(self._refresh_moves)
        filters.addWidget(self._move_search, stretch=2)

        self._move_type_combo = QComboBox()
        self._move_type_combo.currentIndexChanged.connect(self._refresh_moves)
        filters.addWidget(self._move_type_combo, stretch=1)

        self._move_cat_combo = QComboBox()
        self._move_cat_combo.addItem(tr("cat_all"), "all")
        self._move_cat_combo.addItem(tr("cat_physical"), "physical")
        self._move_cat_combo.addItem(tr("cat_special"), "special")
        self._move_cat_combo.addItem(tr("cat_status"), "status")
        self._move_cat_combo.currentIndexChanged.connect(self._refresh_moves)
        filters.addWidget(self._move_cat_combo, stretch=1)
        lay.addLayout(filters)

        self._moves_table = QTableWidget(0, 6)
        self._moves_table.setHorizontalHeaderLabels(
            [tr("col_move"), tr("col_type"), tr("col_category_full"), tr("col_power_full"), tr("col_accuracy_full"), tr("col_pp")]
        )
        self._moves_table.verticalHeader().setVisible(False)
        self._moves_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._moves_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._moves_table.setAlternatingRowColors(True)
        mh = self._moves_table.horizontalHeader()
        mh.setSectionResizeMode(0, QHeaderView.Stretch)
        for col in range(1, 6):
            mh.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self._moves_table.itemSelectionChanged.connect(self._on_move_selected)
        lay.addWidget(self._moves_table, stretch=1)

        detail_card = QFrame()
        detail_card.setProperty("surface", "card")
        dl = QVBoxLayout(detail_card)
        dl.setContentsMargins(12, 8, 12, 8)
        dl.setSpacing(4)
        self._move_desc_lbl = QLabel("Selecciona un movimiento para ver su descripción y especies que lo aprenden.")
        self._move_desc_lbl.setWordWrap(True)
        self._move_learners_lbl = QLabel("")
        self._move_learners_lbl.setWordWrap(True)
        self._move_learners_lbl.setProperty("role", "muted")
        dl.addWidget(self._move_desc_lbl)
        dl.addWidget(self._move_learners_lbl)
        lay.addWidget(detail_card)
        return w

    def _build_abilities_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(8)

        self._ab_search = QLineEdit()
        self._ab_search.setPlaceholderText("Buscar habilidad por nombre o efecto...")
        self._ab_search.textChanged.connect(self._refresh_abilities)
        lay.addWidget(self._ab_search)

        self._ab_table = QTableWidget(0, 2)
        self._ab_table.setHorizontalHeaderLabels(["Habilidad", "Descripción"])
        self._ab_table.verticalHeader().setVisible(False)
        self._ab_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._ab_table.setSelectionBehavior(QAbstractItemView.SelectRows)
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
        self._ab_holders_lbl = QLabel("Selecciona una habilidad para ver qué especies la tienen en la entrega activa.")
        self._ab_holders_lbl.setWordWrap(True)
        self._ab_holders_lbl.setProperty("role", "muted")
        dl.addWidget(self._ab_holders_lbl)
        lay.addWidget(detail_card)
        return w

    def _build_natures_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)

        self._natures_table = QTableWidget(0, 4)
        self._natures_table.setHorizontalHeaderLabels(["Naturaleza", "Inglés (Showdown)", "Sube (+10%)", "Baja (−10%)"])
        self._natures_table.verticalHeader().setVisible(False)
        self._natures_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._natures_table.setAlternatingRowColors(True)
        nh = self._natures_table.horizontalHeader()
        for col in range(4):
            nh.setSectionResizeMode(col, QHeaderView.Stretch)
        lay.addWidget(self._natures_table)
        return w

    def _on_game_changed(self, _game: GameContext) -> None:
        self._reload_all()

    def retranslate_ui(self, _lang: str = "") -> None:
        self._tabs.setTabText(0, tr("tab_move_dex"))
        self._tabs.setTabText(1, tr("tab_ability_dex"))
        self._tabs.setTabText(2, tr("tab_natures"))
        self._move_search.setPlaceholderText(tr("search_move_placeholder"))
        self._ab_search.setPlaceholderText(tr("search_ability_placeholder"))
        self._move_cat_combo.setItemText(0, tr("cat_all"))
        self._move_cat_combo.setItemText(1, tr("cat_physical"))
        self._move_cat_combo.setItemText(2, tr("cat_special"))
        self._move_cat_combo.setItemText(3, tr("cat_status"))
        self._moves_table.setHorizontalHeaderLabels(
            [tr("col_move"), tr("col_type"), tr("col_category_full"), tr("col_power_full"), tr("col_accuracy_full"), tr("col_pp")]
        )
        self._ab_table.setHorizontalHeaderLabels([tr("col_ability"), tr("col_description")])
        self._natures_table.setHorizontalHeaderLabels(
            [tr("col_nature"), tr("col_en_showdown"), tr("col_stat_up"), tr("col_stat_down")]
        )
        self._move_desc_lbl.setText(tr("move_select_hint"))
        self._ab_holders_lbl.setText(tr("ability_select_hint"))
        self._reload_all()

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
        self._moves_table.setRowCount(len(self._moves))
        for r, mv in enumerate(self._moves):
            n_it = QTableWidgetItem(mv.name)
            n_it.setData(Qt.UserRole, mv)
            t_it = QTableWidgetItem(mv.type_info.name)
            t_it.setForeground(QColor(mv.type_info.color_hex))
            self._moves_table.setItem(r, 0, n_it)
            self._moves_table.setItem(r, 1, t_it)
            self._moves_table.setItem(r, 2, QTableWidgetItem(mv.category_es))
            self._moves_table.setItem(r, 3, QTableWidgetItem(str(mv.power) if mv.power else "—"))
            self._moves_table.setItem(r, 4, QTableWidgetItem(f"{mv.accuracy}%" if mv.accuracy else "—"))
            self._moves_table.setItem(r, 5, QTableWidgetItem(str(mv.pp) if mv.pp else "—"))

    def _on_move_selected(self) -> None:
        rows = self._moves_table.selectionModel().selectedRows()
        if not rows:
            return
        mv: MoveInfo | None = self._moves_table.item(rows[0].row(), 0).data(Qt.UserRole)
        if mv is None:
            return
        self._move_desc_lbl.setText(f"{mv.name} ({mv.name_en}): {mv.description or 'Sin descripción.'}")
        learners = self._ctrl.repo.get_pokemon_learning_move(mv.id, self._ctrl.active_game.id)
        if learners:
            preview = ", ".join(m.display_name for m in learners[:18])
            extra = f" (+{len(learners) - 18} más)" if len(learners) > 18 else ""
            self._move_learners_lbl.setText(f"Aprendido en {self._ctrl.active_game.short_name} por: {preview}{extra}")
        else:
            self._move_learners_lbl.setText(f"Ninguna especie registrada aprende este movimiento en {self._ctrl.active_game.short_name}.")

    def _refresh_abilities(self) -> None:
        game = self._ctrl.active_game
        self._abilities = self._ctrl.repo.list_abilities(
            game.generation_id,
            search=self._ab_search.text(),
        )
        self._ab_table.setRowCount(len(self._abilities))
        for r, ab in enumerate(self._abilities):
            n_it = QTableWidgetItem(ab.name)
            n_it.setData(Qt.UserRole, ab)
            self._ab_table.setItem(r, 0, n_it)
            self._ab_table.setItem(r, 1, QTableWidgetItem(ab.description))

    def _on_ability_selected(self) -> None:
        rows = self._ab_table.selectionModel().selectedRows()
        if not rows:
            return
        ab: AbilityInfo | None = self._ab_table.item(rows[0].row(), 0).data(Qt.UserRole)
        if ab is None:
            return
        holders = self._ctrl.repo.get_pokemon_with_ability(ab.id, self._ctrl.active_game.id)
        if not self._ctrl.active_game.has_abilities:
            self._ab_holders_lbl.setText(f"Las habilidades no estaban activas en {self._ctrl.active_game.short_name}.")
        elif holders:
            preview = ", ".join(m.display_name for m in holders[:20])
            extra = f" (+{len(holders) - 20} más)" if len(holders) > 20 else ""
            self._ab_holders_lbl.setText(f"Especies con {ab.name}: {preview}{extra}")
        else:
            self._ab_holders_lbl.setText(f"Ninguna especie registrada tiene {ab.name} en {self._ctrl.active_game.short_name}.")

    def _refresh_natures(self) -> None:
        stat_names = {
            "atk": "Ataque",
            "def": "Defensa",
            "spa": "Ataque Especial",
            "spd": "Defensa Especial",
            "spe": "Velocidad",
        }
        natures = self._ctrl.repo.list_natures()
        self._natures_table.setRowCount(len(natures))
        for r, nat in enumerate(natures):
            self._natures_table.setItem(r, 0, QTableWidgetItem(nat.name))
            self._natures_table.setItem(r, 1, QTableWidgetItem(nat.name_en))
            inc_it = QTableWidgetItem(stat_names.get(nat.increased_stat or "", "— (Neutra)"))
            dec_it = QTableWidgetItem(stat_names.get(nat.decreased_stat or "", "— (Neutra)"))
            if not nat.is_neutral:
                inc_it.setForeground(QColor("#4ade80"))
                dec_it.setForeground(QColor("#f87171"))
            else:
                inc_it.setForeground(QColor("#9ca3af"))
                dec_it.setForeground(QColor("#9ca3af"))
            self._natures_table.setItem(r, 2, inc_it)
            self._natures_table.setItem(r, 3, dec_it)
