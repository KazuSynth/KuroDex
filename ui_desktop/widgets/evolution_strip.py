"""True Evolution Tree widget with form-aware stages (Regional, Mega, Primal, Gigamax, linear, branched)."""

from __future__ import annotations

from collections import defaultdict

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from core.models import EvolutionStage
from ui_desktop.app_state import SpriteManager
from ui_desktop.widgets.controls import HorizontalScrollArea


class _EvoNodeCard(QFrame):
    """Clickable evolution stage card displaying sprite, species/form name, and optional condition."""

    clicked = Signal(int)

    def __init__(
        self,
        stage: EvolutionStage,
        sprites: SpriteManager,
        active_species_id: int,
        generation_id: int,
        shiny: bool,
        *,
        active_form_id: int | None = None,
        show_condition: bool = False,
        compact: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._form_id = stage.default_form_id
        is_active = (
            stage.default_form_id == active_form_id
            if active_form_id is not None
            else stage.species_id == active_species_id
        )

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        long_name = len(stage.name) > 12
        width = 96 if long_name else (88 if compact else 86)
        height = (90 if show_condition else (82 if long_name else 74)) if compact else (84 if long_name else 78)
        self.setFixedSize(width, height)

        if is_active:
            self.setStyleSheet(
                "QFrame { background-color: #241418; border: 1.5px solid #dc2626; border-radius: 9px; }"
                "QLabel { border: none; background: transparent; }"
            )
        else:
            self.setStyleSheet(
                "QFrame { background-color: #1a1e24; border: 1px solid #262b34; border-radius: 9px; }"
                "QFrame:hover { background-color: #232830; border-color: #4b5563; }"
                "QLabel { border: none; background: transparent; }"
            )

        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(1)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        rel_path = stage.shiny_path if shiny else stage.sprite_path
        icon_px = 34 if (compact and show_condition) else (38 if compact else 42)
        pm = sprites.get_pixmap(
            rel_path,
            size=icon_px,
            form_id=stage.default_form_id,
            generation_id=generation_id,
            shiny=shiny,
            fallback_name=stage.name,
        )
        sp_lbl = QLabel()
        sp_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sp_lbl.setPixmap(pm)
        lay.addWidget(sp_lbl)

        name_lbl = QLabel(stage.name)
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setWordWrap(True)
        name_lbl.setStyleSheet(
            f"font-size: 10px; font-weight: {'700' if is_active else '600'}; color: #f3f4f6;"
        )
        lay.addWidget(name_lbl)

        if show_condition and stage.evolution_detail:
            cond_lbl = QLabel(stage.evolution_detail)
            cond_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cond_lbl.setWordWrap(True)
            cond_lbl.setStyleSheet("font-size: 9px; color: #9ca3af;")
            lay.addWidget(cond_lbl)

        tip = f"{stage.name}\nMétodo: {stage.evolution_detail}" if stage.evolution_detail else stage.name
        self.setToolTip(tip)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self._form_id)
        super().mouseReleaseEvent(event)


class EvolutionStrip(QWidget):
    """Interactive evolutionary tree displaying visible evolution methods & form-specific branches."""

    stage_clicked = Signal(int)  # emits stage.default_form_id

    def __init__(self, sprites: SpriteManager, parent=None) -> None:
        super().__init__(parent)
        self._sprites = sprites
        self._last_args: tuple[list[EvolutionStage], int, int, bool, int | None] | None = None
        self._sprites.sprite_loaded.connect(self._on_sprite_loaded)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(4)

        self._scroll = HorizontalScrollArea()
        self._scroll.setMinimumHeight(88)
        self._scroll.setMaximumHeight(248)

        self._container = QWidget()
        self._root_lay = QHBoxLayout(self._container)
        self._root_lay.setContentsMargins(4, 4, 4, 4)
        self._root_lay.setSpacing(6)
        self._root_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._scroll.setWidget(self._container)
        outer.addWidget(self._scroll)

        self._summary_lbl = QLabel("")
        self._summary_lbl.setWordWrap(True)
        self._summary_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._summary_lbl.setStyleSheet("font-size: 11px; color: #9ca3af; padding: 0px 4px;")
        self._summary_lbl.hide()
        outer.addWidget(self._summary_lbl)

    def _on_sprite_loaded(self, rel_path: str) -> None:
        if self._last_args is None:
            return
        stages, active_sid, gen_id, shiny, active_fid = self._last_args
        if any(rel_path in (s.sprite_path, s.shiny_path) for s in stages):
            self.set_chain(stages, active_sid, gen_id, shiny=shiny, active_form_id=active_fid)

    def _make_arrow_with_condition(self, condition: str = "") -> QWidget:
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(1)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if condition:
            c_lbl = QLabel(condition)
            c_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_lbl.setWordWrap(True)
            c_lbl.setMaximumWidth(84)
            c_lbl.setStyleSheet("font-size: 9px; color: #d1d5db; font-weight: 500;")
            lay.addWidget(c_lbl)

        arrow = QLabel("→")
        arrow.setProperty("role", "muted")
        arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(arrow)
        return box

    def _make_card(
        self,
        stage: EvolutionStage,
        active_species_id: int,
        generation_id: int,
        shiny: bool,
        *,
        active_form_id: int | None = None,
        show_condition: bool = False,
        compact: bool = False,
    ) -> _EvoNodeCard:
        card = _EvoNodeCard(
            stage,
            self._sprites,
            active_species_id,
            generation_id,
            shiny,
            active_form_id=active_form_id,
            show_condition=show_condition,
            compact=compact,
        )
        card.clicked.connect(self.stage_clicked.emit)
        return card

    def _build_subtree(
        self,
        stage: EvolutionStage,
        children_map: dict[int, list[EvolutionStage]],
        active_species_id: int,
        generation_id: int,
        shiny: bool,
        *,
        active_form_id: int | None = None,
        compact: bool = False,
        show_self_condition: bool = False,
    ) -> QWidget:
        wrapper = QWidget()
        lay = QHBoxLayout(wrapper)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        lay.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        lay.addWidget(
            self._make_card(
                stage,
                active_species_id,
                generation_id,
                shiny,
                active_form_id=active_form_id,
                show_condition=show_self_condition,
                compact=compact,
            )
        )

        kids = children_map.get(stage.default_form_id, [])
        if not kids:
            return wrapper

        if len(kids) == 1:
            lay.addWidget(self._make_arrow_with_condition(kids[0].evolution_detail))
            lay.addWidget(
                self._build_subtree(
                    kids[0],
                    children_map,
                    active_species_id,
                    generation_id,
                    shiny,
                    active_form_id=active_form_id,
                    compact=compact,
                    show_self_condition=False,
                )
            )
            return wrapper

        lay.addWidget(self._make_arrow_with_condition(""))

        all_leaves = all(not children_map.get(k.default_form_id) for k in kids)
        if all_leaves and len(kids) >= 4:
            grid_host = QWidget()
            grid = QGridLayout(grid_host)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(5)
            cols = (len(kids) + 1) // 2
            for idx, kid in enumerate(kids):
                card = self._make_card(
                    kid,
                    active_species_id,
                    generation_id,
                    shiny,
                    active_form_id=active_form_id,
                    show_condition=True,
                    compact=True,
                )
                grid.addWidget(card, idx // cols, idx % cols)
            lay.addWidget(grid_host)
            return wrapper

        branch_host = QWidget()
        vlay = QVBoxLayout(branch_host)
        vlay.setContentsMargins(0, 0, 0, 0)
        vlay.setSpacing(5)
        for kid in kids:
            vlay.addWidget(
                self._build_subtree(
                    kid,
                    children_map,
                    active_species_id,
                    generation_id,
                    shiny,
                    active_form_id=active_form_id,
                    compact=True,
                    show_self_condition=True,
                )
            )
        lay.addWidget(branch_host)
        return wrapper

    def set_chain(
        self,
        stages: list[EvolutionStage],
        active_species_id: int,
        generation_id: int,
        shiny: bool = False,
        *,
        active_form_id: int | None = None,
    ) -> None:
        self._last_args = (stages, active_species_id, generation_id, shiny, active_form_id)

        while self._root_lay.count():
            item = self._root_lay.takeAt(0)
            if item is not None:
                widget = item.widget()
                if widget is not None:
                    widget.hide()
                    widget.setParent(None)
                    widget.deleteLater()

        if not stages:
            lbl = QLabel("Sin cadena evolutiva registrada")
            lbl.setProperty("role", "muted")
            self._root_lay.addWidget(lbl)
            self._scroll.setFixedHeight(52)
            self._summary_lbl.hide()
            return

        # Map each species' primary stage form_id so appended Mega/G-Max stages attach cleanly to their base species
        primary_form_by_species: dict[int, EvolutionStage] = {}
        for s in stages:
            if s.species_id not in primary_form_by_species:
                primary_form_by_species[s.species_id] = s

        by_form_id = {s.default_form_id: s for s in stages}
        children_map: dict[int, list[EvolutionStage]] = defaultdict(list)
        roots: list[EvolutionStage] = []

        for s in stages:
            parent_sp = s.evolves_from_species_id
            parent_stage = primary_form_by_species.get(parent_sp) if parent_sp is not None else None
            if parent_stage is None or parent_stage.default_form_id == s.default_form_id:
                roots.append(s)
            else:
                children_map[parent_stage.default_form_id].append(s)

        has_branches = any(len(kids) > 1 for kids in children_map.values())
        for root_stage in roots:
            tree_widget = self._build_subtree(
                root_stage,
                children_map,
                active_species_id,
                generation_id,
                shiny,
                active_form_id=active_form_id,
                compact=has_branches,
                show_self_condition=False,
            )
            self._root_lay.addWidget(tree_widget)

        if has_branches:
            max_rows = max(
                2 if all(not children_map.get(k.default_form_id) for k in kids) and len(kids) >= 4 else len(kids)
                for kids in children_map.values()
                if len(kids) > 1
            )
            self._scroll.setFixedHeight(min(246, max(188, max_rows * 94 + 16)))
        else:
            self._scroll.setFixedHeight(98)

        # Summary caption under the tree
        active_stage = (
            by_form_id.get(active_form_id)
            if active_form_id is not None and active_form_id in by_form_id
            else primary_form_by_species.get(active_species_id)
        )
        if active_stage is not None:
            parent_sp = active_stage.evolves_from_species_id
            parent = primary_form_by_species.get(parent_sp) if parent_sp is not None else None
            if parent is not None and parent.default_form_id == active_stage.default_form_id:
                parent = None
            kids = children_map.get(active_stage.default_form_id, [])
            summary_parts: list[str] = []
            if parent and active_stage.evolution_detail:
                summary_parts.append(f"Evoluciona de {parent.name}: {active_stage.evolution_detail}")
            if len(kids) == 1 and kids[0].evolution_detail:
                summary_parts.append(f"Evoluciona a {kids[0].name}: {kids[0].evolution_detail}")
            elif len(kids) > 1:
                summary_parts.append(f"Tiene {len(kids)} evoluciones posibles (método visible en cada tarjeta)")
            if summary_parts:
                self._summary_lbl.setText("  •  ".join(summary_parts))
                self._summary_lbl.show()
            else:
                self._summary_lbl.hide()
        else:
            self._summary_lbl.hide()
