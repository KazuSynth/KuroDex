"""Pokémon Showdown plain-text import/export for KuroDex. Pure Python, zero GUI dependencies."""

from __future__ import annotations

import re

from core.models import MoveInfo, TeamMember
from core.repository import PokedexRepository


def export_showdown(members: list[TeamMember], has_abilities: bool = True) -> str:
    """Serialize team members to standard Pokémon Showdown export format."""
    blocks: list[str] = []
    for member in members:
        header = member.pokemon.showdown_name
        if member.item.strip():
            header = f"{header} @ {member.item.strip()}"
        lines = [header]

        ab = member.effective_ability(has_abilities)
        if ab is not None:
            lines.append(f"Ability: {ab.name_en}")

        if member.nature is not None:
            lines.append(f"{member.nature.name_en} Nature")

        for mv in member.moves[:4]:
            lines.append(f"- {mv.name_en}")

        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _parse_species_header(header_line: str) -> tuple[str, str]:
    """Extract (species_or_form_name, item) from Showdown first line.

    Supports formats like:
    - 'Samurott @ Mystic Water'
    - 'Nickname (Samurott) (M) @ Leftovers'
    - 'Rotom-Wash (F)'
    """
    item = ""
    left = header_line.strip()
    if "@" in left:
        left, item = left.split("@", 1)
        left = left.strip()
        item = item.strip()

    # Strip trailing gender marker (M) or (F)
    left = re.sub(r"\s*\([MF]\)\s*$", "", left).strip()

    # If nickname format 'Nick (Species)', extract content inside last parentheses
    match = re.search(r"\(([^()]+)\)\s*$", left)
    if match:
        species = match.group(1).strip()
    else:
        species = left
    return species, item


def import_showdown(
    text: str,
    repo: PokedexRepository,
    game_id: int,
) -> tuple[list[TeamMember], list[str]]:
    """Parse Pokémon Showdown paste into TeamMember objects validated against active game.

    Returns (parsed_members, warning_messages).
    """
    game = repo.get_game(game_id)
    warnings: list[str] = []
    members: list[TeamMember] = []

    raw_blocks = [blk.strip() for blk in re.split(r"\n\s*\n", text.strip()) if blk.strip()]
    for block in raw_blocks:
        if len(members) >= 6:
            warnings.append("Se omitieron integrantes extra: un equipo admite máximo 6 Pokémon.")
            break

        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue

        species_raw, item = _parse_species_header(lines[0])
        pokemon = repo.find_pokemon_by_showdown_name(species_raw, game_id)
        if pokemon is None:
            warnings.append(
                f"'{species_raw}' no está disponible en {game.short_name} (Gen {game.roman_generation})."
            )
            continue

        active_ability = pokemon.ability1 if game.has_abilities else None
        nature = None
        moves: list[MoveInfo] = []

        for line in lines[1:]:
            if line.lower().startswith("ability:"):
                ab_name = line.split(":", 1)[1].strip()
                if game.has_abilities:
                    found_ab = repo.find_ability_by_name(ab_name, game.generation_id)
                    if found_ab:
                        active_ability = found_ab
                    else:
                        warnings.append(f"Habilidad '{ab_name}' no encontrada en Gen {game.roman_generation}.")
            elif line.lower().endswith(" nature"):
                nat_name = line[:-7].strip()
                found_nat = repo.find_nature_by_name(nat_name)
                if found_nat:
                    nature = found_nat
            elif line.startswith("-"):
                mv_name = line[1:].strip()
                if mv_name and len(moves) < 4:
                    found_mv = repo.find_move_by_name(mv_name, game.generation_id)
                    if found_mv:
                        moves.append(found_mv)
                    else:
                        warnings.append(
                            f"Movimiento '{mv_name}' no existe en Gen {game.roman_generation} (omitido en {pokemon.name})."
                        )

        members.append(
            TeamMember(
                slot_index=len(members),
                pokemon=pokemon,
                active_ability=active_ability,
                nature=nature,
                moves=moves,
                item=item,
            )
        )

    return members, warnings
