package com.kurodex.app.domain.repository

import com.kurodex.app.domain.engine.TypeEngine
import com.kurodex.app.domain.model.AbilityInfo
import com.kurodex.app.domain.model.EncounterEntry
import com.kurodex.app.domain.model.EvolutionStage
import com.kurodex.app.domain.model.GameContext
import com.kurodex.app.domain.model.ItemInfo
import com.kurodex.app.domain.model.LearnsetEntry
import com.kurodex.app.domain.model.MoveInfo
import com.kurodex.app.domain.model.NatureInfo
import com.kurodex.app.domain.model.PokemonForm
import com.kurodex.app.domain.model.SavedTeam
import com.kurodex.app.domain.model.SavedTeamSlot
import com.kurodex.app.domain.model.TeamMember
import com.kurodex.app.domain.model.TrackerEntry
import com.kurodex.app.domain.model.TrackerProfile
import com.kurodex.app.domain.model.TrackerSummary
import com.kurodex.app.domain.model.TypeInfo

interface PokedexDataSource {
    fun setLanguage(langCode: String)
    fun listGenerations(includeGlobal: Boolean = true): List<GameContext>
    fun getGenerationContext(generationId: Int): GameContext
    fun getGame(gameId: Int): GameContext
    fun getGenerationsForSpecies(speciesId: Int): List<GameContext>
    fun getGenerationsForForm(formId: Int, speciesId: Int): List<GameContext>
    fun getLatestGenerationForForm(formId: Int, speciesId: Int): GameContext
    fun getLatestGameWithLearnset(formId: Int, speciesId: Int): GameContext?
    fun listTypes(generationId: Int): List<TypeInfo>
    fun getTypeEngine(gameId: Int): TypeEngine
    fun listNatures(
        search: String = "",
        increasedStat: String? = null,
        decreasedStat: String? = null,
        neutralOnly: Boolean = false,
    ): List<NatureInfo>

    fun listPokemon(
        gameId: Int,
        regionalOnly: Boolean = false,
        includeAltForms: Boolean = false,
        formFilter: String = "default",
        search: String = "",
        typeId: Int? = null,
        type2Id: Int? = null,
        rarity: String = "all",
        caughtFilter: String = "all",
        profileId: Int? = null,
    ): List<PokemonForm>

    fun getPokemonForm(formId: Int, gameId: Int, profileId: Int? = null): PokemonForm?
    fun getFormsForSpecies(
        speciesId: Int,
        gameId: Int,
        profileId: Int? = null,
        includeAllForms: Boolean = false,
    ): List<PokemonForm>
    fun getEvolutionChain(speciesId: Int, gameId: Int, formId: Int? = null): List<EvolutionStage>
    fun getLearnset(
        formId: Int,
        gameId: Int,
        method: String? = null,
        fallbackToBaseForm: Boolean = true,
        fallbackToLatestGen: Boolean = false,
    ): List<LearnsetEntry>
    fun getEncounters(formId: Int, gameId: Int): List<EncounterEntry>

    fun listMoves(
        generationId: Int,
        search: String = "",
        typeId: Int? = null,
        category: String = "all",
    ): List<MoveInfo>

    fun listAbilities(generationId: Int, search: String = ""): List<AbilityInfo>
    fun listItems(
        generationId: Int = 9,
        search: String = "",
        categoryKey: String = "all",
    ): List<ItemInfo> = emptyList()
    fun getTopSpeedThreats(gameId: Int, limit: Int = 8): List<PokemonForm>

    fun findPokemonByShowdownName(rawName: String, gameId: Int): PokemonForm?
    fun findMoveByName(rawName: String, generationId: Int): MoveInfo?
    fun findAbilityByName(rawName: String, generationId: Int): AbilityInfo?
    fun findNatureByName(rawName: String): NatureInfo?

    fun listTrackerProfiles(): List<TrackerProfile>
    fun getTrackerProfile(profileId: Int): TrackerProfile
    fun createTrackerProfile(name: String, baseGameId: Int = 0, notes: String = ""): TrackerProfile
    fun updateTrackerProfile(
        profileId: Int,
        name: String? = null,
        baseGameId: Int? = null,
        notes: String? = null,
    ): TrackerProfile
    fun deleteTrackerProfile(profileId: Int)

    fun setTrackerStatus(
        gameId: Int,
        formId: Int,
        caught: Boolean? = null,
        shinyCaught: Boolean? = null,
        nickname: String? = null,
        notes: String? = null,
        level: Int? = null,
        abilityIdSet: Boolean = false,
        abilityId: Int? = null,
        natureIdSet: Boolean = false,
        natureId: Int? = null,
        item: String? = null,
        moveIds: List<Int>? = null,
        profileId: Int? = null,
    ): TrackerEntry

    fun buildTeamMemberFromTracker(
        formId: Int,
        gameId: Int,
        slotIndex: Int = 0,
        profileId: Int? = null,
    ): TeamMember?

    fun getTrackerSummary(
        gameId: Int,
        regionalOnly: Boolean = false,
        profileId: Int? = null,
    ): TrackerSummary

    fun listTeams(gameId: Int): List<SavedTeam>
    fun saveTeam(
        gameId: Int,
        teamName: String,
        slots: List<SavedTeamSlot>,
        teamId: Int? = null,
    ): Int
    fun deleteTeam(teamId: Int)
}
