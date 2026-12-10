"""Reusable Qt6 widgets for KuroDex."""

from ui_desktop.widgets.evolution_strip import EvolutionStrip
from ui_desktop.widgets.icons import make_svg_icon
from ui_desktop.widgets.pokemon_card import PokemonCardDelegate, PokemonCatalogModel
from ui_desktop.widgets.stat_bar import StatBarRow
from ui_desktop.widgets.type_badge import TypeBadge

__all__ = [
    "EvolutionStrip",
    "PokemonCardDelegate",
    "PokemonCatalogModel",
    "StatBarRow",
    "TypeBadge",
    "make_svg_icon",
]
