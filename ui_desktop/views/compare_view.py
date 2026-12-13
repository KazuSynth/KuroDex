"""Side-by-side Pokémon Comparator View with Nintendo DS-style picker and clickable ability cards."""

from __future__ import annotations

from ui_desktop.qt_compat import QSize, Qt, QTimer, Signal
from ui_desktop.qt_compat import QIcon
from ui_desktop.qt_compat import (
    QBoxLayout,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.i18n import tr
from core.models import AbilityInfo, GameContext, PokemonForm
from ui_desktop.app_state import AppController
from ui_desktop.widgets.controls import ClickableAbilityCard, NoWheelComboBox, SearchableComboBox
from ui_desktop.widgets.ds_list_delegate import DsPokemonPickerDialog
from ui_desktop.widgets.flow_layout import FlowWidget
from ui_desktop.widgets.stat_bar import StatBarRow
from ui_desktop.widgets.type_badge import TypeBadge


class _CompareColumn(QFrame):
    """One side of the side-by-side species/form comparator."""

    changed = Signal()

    def __init__(self, controller: AppController, side_label: str, parent=None) -> None:
        super().__init__(parent)
        self._ctrl = controller
        self._catalog: list[PokemonForm] = []
        self._current: PokemonForm | None = None
        self._column_game: GameContext = controller.active_game
        self._selected_ability: AbilityInfo | None = None
        self._form_combo_ids: list[int] = []
        self._version_combo_ids: list[int] = []

        self.setProperty("surface", "panel")
        self.setMinimumWidth(0)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        head = QHBoxLayout()
        self._side_lbl = QLabel(side_label)
        self._side_lbl.setProperty("role", "sectionTitle")
        head.addWidget(self._side_lbl)
        head.addStretch()
        lay.addLayout(head)

        # Single sleek DS-style Pokémon selector button (replaces old plain dropdown + extra button)
        pick_row = QHBoxLayout()
        pick_row.setSpacing(8)
        self._pokemon_pick_btn = QPushButton(tr("compare_pick_btn"))
        self._pokemon_pick_btn.setIconSize(QSize(28, 28))
        self._pokemon_pick_btn.setMinimumHeight(38)
        self._pokemon_pick_btn.setCursor(Qt.PointingHandCursor)
        self._pokemon_pick_btn.setStyleSheet(
            "QPushButton { text-align: left; padding: 4px 12px; font-weight: 600; "
            "background-color: #1a1e24; border: 1px solid #303744; border-radius: 8px; }"
            "QPushButton:hover { border-color: #dc2626; background-color: #21262e; }"
        )
        self._pokemon_pick_btn.setToolTip(tr("compare_pick_tip"))
        self._pokemon_pick_btn.clicked.connect(self._open_ds_picker)
        pick_row.addWidget(self._pokemon_pick_btn, stretch=2)

        self._form_combo = NoWheelComboBox()
        self._form_combo.currentIndexChanged.connect(self._on_form_changed)
        pick_row.addWidget(self._form_combo, stretch=1)
        lay.addLayout(pick_row)

        self._version_combo = SearchableComboBox(tr("compare_search_gen"))
        self._version_combo.currentIndexChanged.connect(self._on_version_changed)
        lay.addWidget(self._version_combo)
        self._version_combo.hide()

        self._caught_build_lbl = QLabel("")
        self._caught_build_lbl.setWordWrap(True)
        self._caught_build_lbl.setStyleSheet("color: #4ade80; font-size: 11px;")
        self._caught_build_lbl.hide()
        lay.addWidget(self._caught_build_lbl)

        # Sprite & Types
        top_info = QHBoxLayout()
        top_info.setSpacing(12)
        self._sprite_lbl = QLabel()
        self._sprite_lbl.setFixedSize(96, 96)
        self._sprite_lbl.setAlignment(Qt.AlignCenter)
        top_info.addWidget(self._sprite_lbl)

        meta_col = QVBoxLayout()
        meta_col.setSpacing(4)
        self._name_lbl = QLabel("—")
        self._name_lbl.setProperty("role", "detailName")
        self._name_lbl.setWordWrap(True)
        self._genus_lbl = QLabel("")
        self._genus_lbl.setProperty("role", "muted")
        self._types_lay = QHBoxLayout()
        self._types_lay.setSpacing(6)
        self._types_lay.setAlignment(Qt.AlignLeft)
        meta_col.addWidget(self._name_lbl)
        meta_col.addWidget(self._genus_lbl)
        meta_col.addLayout(self._types_lay)
        meta_col.addStretch()
        top_info.addLayout(meta_col, stretch=1)
        lay.addLayout(top_info)

        # Clickable Ability Description Cards (Primary & Hidden — no extra combo/buttons!)
        self._abilities_desc_frame = QWidget()
        self._abilities_desc_lay = QVBoxLayout(self._abilities_desc_frame)
        self._abilities_desc_lay.setContentsMargins(0, 0, 0, 0)
        self._abilities_desc_lay.setSpacing(6)
        lay.addWidget(self._abilities_desc_frame)

        # Stat bars
        self._bars: dict[str, StatBarRow] = {}
        for key in ("HP", "ATQ", "DEF", "ATQ. ESP", "DEF. ESP", "VEL"):
            bar = StatBarRow(key)
            self._bars[key] = bar
            lay.addWidget(bar)

        self._total_lbl = QLabel("Total: 0")
        self._total_lbl.setProperty("role", "totalBadge")
        lay.addWidget(self._total_lbl, alignment=Qt.AlignRight)

        # Weaknesses & Resistances
        weak_box = QFrame()
        weak_box.setProperty("surface", "weakness")
        wl = QVBoxLayout(weak_box)
        wl.setContentsMargins(10, 8, 10, 10)
        self._weak_title = QLabel(tr("compare_weak"))
        self._weak_title.setProperty("role", "weakTitle")
        wl.addWidget(self._weak_title)
        self._weak_flow = FlowWidget(h_spacing=5, v_spacing=5)
        wl.addWidget(self._weak_flow)
        lay.addWidget(weak_box)

        res_box = QFrame()
        res_box.setProperty("surface", "resistance")
        rl = QVBoxLayout(res_box)
        rl.setContentsMargins(10, 8, 10, 10)
        self._res_title = QLabel(tr("compare_res_imm"))
        self._res_title.setProperty("role", "resistTitle")
        rl.addWidget(self._res_title)
        self._res_flow = FlowWidget(h_spacing=5, v_spacing=5)
        rl.addWidget(self._res_flow)
        lay.addWidget(res_box)

        lay.addStretch()
        self._ctrl.sprites.sprite_loaded.connect(self._on_sprite_loaded)

    def _on_sprite_loaded(self, rel_path: str) -> None:
        if self._current is not None and rel_path == self._current.sprite_path:
            self._refresh_sprites(self._current)

    def _refresh_sprites(self, mon: PokemonForm) -> None:
        pm = self._ctrl.sprites.get_pixmap(
            mon.sprite_path,
            size=92,
            form_id=mon.form_id,
            generation_id=self._column_game.generation_id,
            fallback_name=mon.name,
            accent_hex=mon.type1.color_hex,
        )
        self._sprite_lbl.setPixmap(pm)

        mini = self._ctrl.sprites.get_pixmap(
            mon.sprite_path,
            size=28,
            form_id=mon.form_id,
            generation_id=self._column_game.generation_id,
            fallback_name=mon.name,
            accent_hex=mon.type1.color_hex,
        )
        self._pokemon_pick_btn.setIcon(QIcon(mini))
        self._pokemon_pick_btn.setText(f" {mon.labeled_name}  ▾")

    @property
    def current(self) -> PokemonForm | None:
        return self._current

    def load_catalog(self, items: list[PokemonForm], default_index: int = 0) -> None:
        self._catalog = items
        if items:
            idx = min(default_index, len(items) - 1)
            mon = items[idx]
            self.set_species_id(mon.species_id, form_id=mon.form_id)

    def set_species_id(self, species_id: int, form_id: int | None = None) -> None:
        active = self._ctrl.active_game
        if active.is_global_catalog:
            avail_games = (
                self._ctrl.repo.get_generations_for_form(form_id, int(species_id))
                if form_id is not None
                else self._ctrl.repo.get_generations_for_species(int(species_id))
            )
            self._version_combo.show()
            target_gid: int | None = None
            if form_id is not None:
                target_gid = self._ctrl.repo.get_latest_generation_for_form(form_id, int(species_id)).id
            sel_idx = len(avail_games) - 1 if avail_games else 0
            for i, g in enumerate(avail_games):
                if target_gid is not None and g.id == target_gid:
                    sel_idx = i
            new_gen_ids = [g.id for g in avail_games]
            self._version_combo.blockSignals(True)
            if new_gen_ids != self._version_combo_ids:
                self._version_combo.clear()
                for g in avail_games:
                    self._version_combo.addItem(f"Generación: {g.name}", g.id)
                self._version_combo_ids = new_gen_ids
            if avail_games:
                self._version_combo.setCurrentIndex(sel_idx)
                self._column_game = avail_games[sel_idx]
            self._version_combo.blockSignals(False)
        else:
            self._version_combo.hide()
            self._column_game = active

        self._reload_forms_for_species(int(species_id), preferred_form_id=form_id)

    def _open_ds_picker(self) -> None:
        all_items = self._ctrl.repo.list_pokemon(
            self._ctrl.active_game.id,
            regional_only=False,
            include_alt_forms=True,
            profile_id=self._ctrl.active_profile_id,
        )
        dlg = DsPokemonPickerDialog(
            all_items,
            self,
            sprites=self._ctrl.sprites,
            generation_id=self._ctrl.active_game.generation_id,
            title=tr("compare_pick_title"),
        )
        if dlg.exec() == QDialog.Accepted and dlg.selected_pokemon is not None:
            mon = dlg.selected_pokemon
            self.set_species_id(mon.species_id, form_id=mon.form_id)

    def _on_version_changed(self, idx: int) -> None:
        if idx < 0 or self._current is None:
            return
        gid = self._version_combo.itemData(idx)
        if gid is not None:
            target_gid = int(gid)
            QTimer.singleShot(0, lambda g=target_gid: self._apply_version_change(g))

    def _apply_version_change(self, target_gid: int) -> None:
        if self._current is None:
            return
        self._column_game = self._ctrl.repo.get_game(target_gid)
        self._reload_forms_for_species(self._current.species_id, preferred_form_id=self._current.form_id)

    def _reload_forms_for_species(self, species_id: int, *, preferred_form_id: int | None = None) -> None:
        active = self._ctrl.active_game
        forms = self._ctrl.repo.get_forms_for_species(
            species_id,
            self._column_game.id,
            profile_id=self._ctrl.active_profile_id,
            include_all_forms=active.is_global_catalog,
        )
        new_fids = [f.form_id for f in forms]
        sel_idx = 0
        for i, f in enumerate(forms):
            if preferred_form_id is not None and f.form_id == preferred_form_id:
                sel_idx = i
        self._form_combo.blockSignals(True)
        if new_fids != self._form_combo_ids:
            self._form_combo.clear()
            for f in forms:
                self._form_combo.addItem(f.form_name, f.form_id)
            self._form_combo_ids = new_fids
        self._form_combo.setCurrentIndex(sel_idx)
        self._form_combo.setEnabled(len(forms) > 1)
        self._form_combo.blockSignals(False)
        if forms:
            chosen = forms[sel_idx]
            reloaded = self._ctrl.repo.get_pokemon_form(
                chosen.form_id, self._column_game.id, profile_id=self._ctrl.active_profile_id
            )
            self._apply_form(reloaded or chosen)

    def _on_form_changed(self, idx: int) -> None:
        if idx < 0:
            return
        fid = self._form_combo.itemData(idx)
        if fid is not None:
            target_fid = int(fid)
            QTimer.singleShot(0, lambda f=target_fid: self._apply_form_change(f))

    def _apply_form_change(self, target_fid: int) -> None:
        if self._current is not None and self._ctrl.active_game.is_global_catalog:
            avail_games = self._ctrl.repo.get_generations_for_form(target_fid, self._current.species_id)
            best_g = self._ctrl.repo.get_latest_generation_for_form(target_fid, self._current.species_id)
            self._column_game = best_g
            new_gen_ids = [g.id for g in avail_games]
            self._version_combo.blockSignals(True)
            if new_gen_ids != self._version_combo_ids:
                self._version_combo.clear()
                for g in avail_games:
                    self._version_combo.addItem(f"Generación: {g.name}", g.id)
                self._version_combo_ids = new_gen_ids
            v_idx = self._version_combo.findData(best_g.id)
            if v_idx >= 0:
                self._version_combo.setCurrentIndex(v_idx)
            self._version_combo.blockSignals(False)
        mon = self._ctrl.repo.get_pokemon_form(
            target_fid, self._column_game.id, profile_id=self._ctrl.active_profile_id
        )
        if mon:
            self._apply_form(mon)

    def _apply_form(self, mon: PokemonForm) -> None:
        self._current = mon
        game = self._column_game
        self._name_lbl.setText(mon.labeled_name)
        self._genus_lbl.setText(mon.genus or mon.rarity_label)
        self._refresh_sprites(mon)

        while self._types_lay.count():
            it = self._types_lay.takeAt(0)
            if it and it.widget():
                w = it.widget()
                w.hide()
                w.setParent(None)
                w.deleteLater()
        for t in mon.types:
            self._types_lay.addWidget(TypeBadge(t))

        self._bars["HP"].set_stat(mon.hp)
        self._bars["ATQ"].set_stat(mon.atk)
        self._bars["DEF"].set_stat(mon.defense)
        self._bars["ATQ. ESP"].set_stat(mon.spa)
        self._bars["DEF. ESP"].set_stat(mon.spd)
        self._bars["VEL"].set_stat(mon.spe)
        self._total_lbl.setText(f"Total: {mon.bst}")

        # Pick initial active ability (preferring captured build's ability if configured)
        self._selected_ability = None
        if game.has_abilities and mon.all_abilities:
            self._selected_ability = mon.all_abilities[0][0]
            if mon.caught_ability_id is not None:
                for ab, _ in mon.all_abilities:
                    if ab.id == mon.caught_ability_id:
                        self._selected_ability = ab
                        break

        # Show captured build details if configured in Progreso de Captura
        if mon.caught:
            member = self._ctrl.repo.build_team_member_from_tracker(
                mon.form_id, game.id, profile_id=self._ctrl.active_profile_id
            )
            parts = [tr("compare_caught_tag", level=mon.caught_level)]
            if mon.nickname:
                parts.append(f"«{mon.nickname}»")
            if member and member.nature:
                parts.append(f"Nat. {member.nature.name} ({member.nature.summary_es})")
            if mon.caught_item:
                parts.append(f"@ {mon.caught_item}")
            if member and member.moves:
                parts.append(tr("compare_moves_prefix", moves=", ".join(m.name for m in member.moves)))
            self._caught_build_lbl.setText(" · ".join(parts))
            self._caught_build_lbl.show()
        else:
            self._caught_build_lbl.hide()

        self._refresh_ability_descriptions()
        self._refresh_matchups()
        self.changed.emit()

    def _refresh_ability_descriptions(self) -> None:
        while self._abilities_desc_lay.count():
            it = self._abilities_desc_lay.takeAt(0)
            if it and it.widget():
                w = it.widget()
                w.hide()
                w.setParent(None)
                w.deleteLater()

        if self._current is None:
            self._abilities_desc_frame.hide()
            return
        if not self._column_game.has_abilities:
            lbl = QLabel(tr("compare_no_ab_gen", roman=self._column_game.roman_generation))
            lbl.setProperty("role", "muted")
            self._abilities_desc_lay.addWidget(lbl)
            self._abilities_desc_frame.show()
            return
        if not self._current.all_abilities:
            self._abilities_desc_frame.hide()
            return

        self._abilities_desc_frame.show()
        for ab, is_hidden in self._current.all_abilities:
            is_sel = self._selected_ability is not None and self._selected_ability.id == ab.id
            card = ClickableAbilityCard(ab, is_hidden=is_hidden, selected=is_sel)
            card.clicked.connect(self._on_ability_clicked)
            self._abilities_desc_lay.addWidget(card)

    def _on_ability_clicked(self, ability: AbilityInfo) -> None:
        self._selected_ability = ability
        self._refresh_ability_descriptions()
        self._refresh_matchups()
        self.changed.emit()

    def _refresh_matchups(self) -> None:
        self._weak_flow.clear()
        self._res_flow.clear()
        if self._current is None:
            return
        profile = self._ctrl.repo.get_type_engine(self._column_game.id).defensive_profile(
            self._current, ability=self._selected_ability
        )
        if not profile.weaknesses:
            lbl = QLabel(tr("none_label"))
            lbl.setProperty("role", "muted")
            self._weak_flow.addWidget(lbl)
        else:
            for t, m in profile.weaknesses:
                tag = "4x" if m >= 4.0 else (f"{m:g}x" if m != 2.0 else "")
                self._weak_flow.addWidget(TypeBadge(t, multiplier_text=tag, compact=True))
        if not profile.resistances and not profile.immunities:
            lbl = QLabel(tr("none_label"))
            lbl.setProperty("role", "muted")
            self._res_flow.addWidget(lbl)
        else:
            for t in profile.immunities:
                self._res_flow.addWidget(TypeBadge(t, multiplier_text="0x", compact=True))
            for t, m in profile.resistances:
                tag = "¼x" if m <= 0.25 else ""
                self._res_flow.addWidget(TypeBadge(t, multiplier_text=tag, compact=True))

    def retranslate_ui(self) -> None:
        self._pokemon_pick_btn.setToolTip(tr("compare_pick_tip"))
        self._weak_title.setText(tr("compare_weak"))
        self._res_title.setText(tr("compare_res_imm"))
        self._version_combo_ids = []
        self._form_combo_ids = []
        if self._current is not None:
            self.set_species_id(self._current.species_id, form_id=self._current.form_id)
        else:
            self._pokemon_pick_btn.setText(tr("compare_pick_btn"))


class CompareView(QWidget):
    """Side-by-side comparison of two Pokémon forms with stat deltas and matchup breakdown."""

    def __init__(self, controller: AppController, parent=None) -> None:
        super().__init__(parent)
        self._ctrl = controller

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        top_bar = QHBoxLayout()
        self._title_lbl = QLabel(tr("compare_header"))
        self._title_lbl.setProperty("role", "pageTitle")
        top_bar.addWidget(self._title_lbl)
        top_bar.addStretch()

        self._swap_btn = QPushButton(tr("compare_swap"))
        self._swap_btn.setCursor(Qt.PointingHandCursor)
        self._swap_btn.clicked.connect(self._swap_sides)
        top_bar.addWidget(self._swap_btn)
        outer.addLayout(top_bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._body = QWidget()
        self._body_lay = QBoxLayout(QBoxLayout.LeftToRight, self._body)
        self._body_lay.setContentsMargins(0, 0, 0, 0)
        self._body_lay.setSpacing(14)

        self._left = _CompareColumn(controller, "Pokémon A")
        self._right = _CompareColumn(controller, "Pokémon B")

        # Center Delta Summary Panel
        self._delta_panel = QFrame()
        self._delta_panel.setProperty("surface", "panel")
        self._delta_panel.setFixedWidth(232)
        dl = QVBoxLayout(self._delta_panel)
        dl.setContentsMargins(14, 16, 14, 16)
        dl.setSpacing(10)

        self._dtitle = QLabel(tr("compare_diff_title"))
        self._dtitle.setProperty("role", "sectionTitle")
        self._dtitle.setAlignment(Qt.AlignCenter)
        dl.addWidget(self._dtitle)

        self._delta_labels: dict[str, QLabel] = {}
        for key in ("HP", "ATQ", "DEF", "ATQ. ESP", "DEF. ESP", "VEL", "TOTAL"):
            row_card = QFrame()
            row_card.setProperty("surface", "card")
            rl = QHBoxLayout(row_card)
            rl.setContentsMargins(10, 6, 10, 6)
            k_lbl = QLabel(key)
            k_lbl.setProperty("role", "muted")
            v_lbl = QLabel("0")
            v_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            f = v_lbl.font()
            f.setBold(True)
            v_lbl.setFont(f)
            rl.addWidget(k_lbl)
            rl.addWidget(v_lbl, stretch=1)
            self._delta_labels[key] = v_lbl
            dl.addWidget(row_card)

        self._verdict_lbl = QLabel("")
        self._verdict_lbl.setWordWrap(True)
        self._verdict_lbl.setAlignment(Qt.AlignCenter)
        self._verdict_lbl.setProperty("role", "muted")
        dl.addWidget(self._verdict_lbl)
        dl.addStretch()

        self._body_lay.addWidget(self._left, stretch=1)
        self._body_lay.addWidget(self._delta_panel)
        self._body_lay.addWidget(self._right, stretch=1)
        scroll.setWidget(self._body)
        outer.addWidget(scroll, stretch=1)

        self._left.changed.connect(self._recompute_deltas)
        self._right.changed.connect(self._recompute_deltas)
        self._ctrl.game_changed.connect(self._on_game_changed)
        self._ctrl.profile_changed.connect(lambda _p: self._load_for_active_game())
        self._ctrl.language_changed.connect(self.retranslate_ui)

        self._load_for_active_game()

    def retranslate_ui(self, _lang: str = "") -> None:
        self._title_lbl.setText(tr("compare_header"))
        self._swap_btn.setText(tr("compare_swap"))
        self._dtitle.setText(tr("compare_diff_title"))
        self._left.retranslate_ui()
        self._right.retranslate_ui()
        self._recompute_deltas()

    def set_compact_mode(self, compact: bool) -> None:
        if compact:
            self._body_lay.setDirection(QBoxLayout.TopToBottom)
            self._delta_panel.setMinimumWidth(0)
            self._delta_panel.setMaximumWidth(16777215)
        else:
            self._body_lay.setDirection(QBoxLayout.LeftToRight)
            self._delta_panel.setFixedWidth(232)

    def _on_game_changed(self, _game: GameContext) -> None:
        self._load_for_active_game()

    def _load_for_active_game(self) -> None:
        items = self._ctrl.repo.list_pokemon(
            self._ctrl.active_game.id,
            regional_only=False,
            profile_id=self._ctrl.active_profile_id,
        )
        self._left.load_catalog(items, default_index=0)
        self._right.load_catalog(items, default_index=min(2, max(0, len(items) - 1)))
        self._recompute_deltas()

    def _swap_sides(self) -> None:
        a = self._left.current
        b = self._right.current
        if a and b:
            self._left.set_species_id(b.species_id, form_id=b.form_id)
            self._right.set_species_id(a.species_id, form_id=a.form_id)

    def load_species_into_left(self, species_id: int, _game_id: int | None = None) -> None:
        self._left.set_species_id(species_id)
        self._recompute_deltas()

    def _recompute_deltas(self) -> None:
        a = self._left.current
        b = self._right.current
        if not a or not b:
            return
        pairs = [
            ("HP", a.hp, b.hp),
            ("ATQ", a.atk, b.atk),
            ("DEF", a.defense, b.defense),
            ("ATQ. ESP", a.spa, b.spa),
            ("DEF. ESP", a.spd, b.spd),
            ("VEL", a.spe, b.spe),
            ("TOTAL", a.bst, b.bst),
        ]
        a_wins = b_wins = 0
        for key, va, vb in pairs:
            diff = va - vb
            lbl = self._delta_labels[key]
            if diff > 0:
                lbl.setText(f"+{diff} ({a.name[:10]})")
                lbl.setStyleSheet("color: #22c55e; font-weight: 700;")
                if key != "TOTAL":
                    a_wins += 1
            elif diff < 0:
                lbl.setText(f"+{abs(diff)} ({b.name[:10]})")
                lbl.setStyleSheet("color: #f87171; font-weight: 700;")
                if key != "TOTAL":
                    b_wins += 1
            else:
                lbl.setText(tr("compare_tie"))
                lbl.setStyleSheet("color: #9ca3af;")

        if a.bst > b.bst:
            self._verdict_lbl.setText(tr("compare_verdict_lead", name=a.name, diff=a.bst - b.bst, wins=a_wins))
        elif b.bst > a.bst:
            self._verdict_lbl.setText(tr("compare_verdict_lead", name=b.name, diff=b.bst - a.bst, wins=b_wins))
        else:
            self._verdict_lbl.setText(tr("compare_verdict_tie", bst=a.bst))
