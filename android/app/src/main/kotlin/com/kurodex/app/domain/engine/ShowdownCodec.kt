package com.kurodex.app.domain.engine

import com.kurodex.app.domain.model.MoveInfo
import com.kurodex.app.domain.model.TeamMember
import com.kurodex.app.domain.repository.PokedexDataSource

object ShowdownCodec {
    private val GENDER_REGEX = Regex("\\s*\\([MF]\\)\\s*$")
    private val PAREN_SPECIES_REGEX = Regex("\\(([^()]+)\\)\\s*$")
    private val BLOCK_SPLIT_REGEX = Regex("\\n\\s*\\n")

    fun exportShowdown(members: List<TeamMember>, hasAbilities: Boolean = true): String {
        return members.joinToString("\n\n") { member ->
            val header = buildString {
                append(member.pokemon.showdownName)
                if (member.item.isNotBlank()) {
                    append(" @ ")
                    append(member.item.trim())
                }
            }
            val lines = mutableListOf(header)
            val ab = member.effectiveAbility(hasAbilities)
            if (ab != null) lines.add("Ability: ${ab.nameEn}")
            if (member.nature != null) lines.add("${member.nature.nameEn} Nature")
            member.moves.take(4).forEach { mv -> lines.add("- ${mv.nameEn}") }
            lines.joinToString("\n")
        }
    }

    internal fun parseSpeciesHeader(headerLine: String): Pair<String, String> {
        var item = ""
        var left = headerLine.trim()
        val atIdx = left.indexOf('@')
        if (atIdx >= 0) {
            item = left.substring(atIdx + 1).trim()
            left = left.substring(0, atIdx).trim()
        }
        left = GENDER_REGEX.replace(left, "").trim()
        val match = PAREN_SPECIES_REGEX.find(left)
        val species = match?.groupValues?.get(1)?.trim() ?: left
        return species to item
    }

    fun importShowdown(
        text: String,
        repo: PokedexDataSource,
        gameId: Int,
    ): Pair<List<TeamMember>, List<String>> {
        val game = repo.getGame(gameId)
        val warnings = mutableListOf<String>()
        val members = mutableListOf<TeamMember>()

        val rawBlocks = text.trim()
            .replace("\r\n", "\n")
            .split(BLOCK_SPLIT_REGEX)
            .map { it.trim() }
            .filter { it.isNotEmpty() }

        for (block in rawBlocks) {
            if (members.size >= 6) {
                warnings.add("Se omitieron integrantes extra: un equipo admite máximo 6 Pokémon.")
                break
            }
            val lines = block.lines().map { it.trim() }.filter { it.isNotEmpty() }
            if (lines.isEmpty()) continue

            val (speciesRaw, item) = parseSpeciesHeader(lines.first())
            val pokemon = repo.findPokemonByShowdownName(speciesRaw, gameId)
            if (pokemon == null) {
                warnings.add("'$speciesRaw' no está disponible en ${game.shortName} (Gen ${game.romanGeneration}).")
                continue
            }

            var activeAbility = if (game.hasAbilities) pokemon.ability1 else null
            var nature = repo.listNatures().firstOrNull { false }
            val moves = mutableListOf<MoveInfo>()

            for (line in lines.drop(1)) {
                when {
                    line.startsWith("ability:", ignoreCase = true) -> {
                        val abName = line.substringAfter(':').trim()
                        if (game.hasAbilities) {
                            val foundAb = repo.findAbilityByName(abName, game.generationId)
                            if (foundAb != null) activeAbility = foundAb
                            else warnings.add("Habilidad '$abName' no encontrada en Gen ${game.romanGeneration}.")
                        }
                    }
                    line.endsWith(" nature", ignoreCase = true) -> {
                        val natName = line.dropLast(7).trim()
                        val foundNat = repo.findNatureByName(natName)
                        if (foundNat != null) nature = foundNat
                    }
                    line.startsWith("-") -> {
                        val mvName = line.drop(1).trim()
                        if (mvName.isNotEmpty() && moves.size < 4) {
                            val foundMv = repo.findMoveByName(mvName, game.generationId)
                            if (foundMv != null) moves.add(foundMv)
                            else warnings.add(
                                "Movimiento '$mvName' no existe en Gen ${game.romanGeneration} (omitido en ${pokemon.name})."
                            )
                        }
                    }
                }
            }

            members.add(
                TeamMember(
                    slotIndex = members.size,
                    pokemon = pokemon,
                    activeAbility = activeAbility,
                    nature = nature,
                    moves = moves,
                    item = item,
                )
            )
        }

        return members to warnings
    }
}
