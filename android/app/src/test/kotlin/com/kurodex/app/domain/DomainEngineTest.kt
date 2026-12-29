package com.kurodex.app.domain

import com.kurodex.app.domain.engine.ShowdownCodec
import com.kurodex.app.domain.engine.SpriteCandidatePlanner
import com.kurodex.app.domain.engine.TeamAnalyzer
import com.kurodex.app.domain.engine.TypeEngine
import com.kurodex.app.domain.engine.classifyRole
import com.kurodex.app.domain.i18n.KuroI18n
import com.kurodex.app.domain.model.AbilityInfo
import com.kurodex.app.domain.model.GameContext
import com.kurodex.app.domain.model.ItemInfo
import com.kurodex.app.domain.model.MoveInfo
import com.kurodex.app.domain.model.NatureInfo
import com.kurodex.app.domain.model.PokemonForm
import com.kurodex.app.domain.model.TeamMember
import com.kurodex.app.domain.model.TypeInfo
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DomainEngineTest {
    private val ground = TypeInfo(5, "ground", "Tierra", "Ground", "#E2BF65", false)
    private val steel = TypeInfo(9, "steel", "Acero", "Steel", "#B7B7CE", false)
    private val psychic = TypeInfo(14, "psychic", "Psíquico", "Psychic", "#F95587", true)
    private val ghost = TypeInfo(8, "ghost", "Fantasma", "Ghost", "#735797", false)
    private val fire = TypeInfo(10, "fire", "Fuego", "Fire", "#EE8130", true)
    private val water = TypeInfo(11, "water", "Agua", "Water", "#6390F0", true)

    private val gen5Game = GameContext(
        id = 11,
        versionGroupId = 11,
        name = "Generación V — Teselia",
        shortName = "Gen V",
        regionTitle = "Teselia (Gen V)",
        generationId = 5,
        maxSpeciesId = 649,
        hasAbilities = true,
        hasPhysicalSpecialSplit = true,
        hasFairyType = false,
        hasMegas = false,
    )

    private val gen1Game = GameContext(
        id = 2,
        versionGroupId = 2,
        name = "Generación I — Kanto",
        shortName = "Gen I",
        regionTitle = "Kanto (Gen I)",
        generationId = 1,
        maxSpeciesId = 151,
        hasAbilities = false,
        hasPhysicalSpecialSplit = false,
        hasFairyType = false,
        hasMegas = false,
    )

    private fun samplePokemon(
        formId: Int,
        speciesId: Int,
        name: String,
        t1: TypeInfo,
        t2: TypeInfo? = null,
        hp: Int = 80,
        atk: Int = 80,
        def: Int = 80,
        spa: Int = 80,
        spd: Int = 80,
        spe: Int = 80,
        ab1: AbilityInfo? = null,
    ) = PokemonForm(
        formId = formId,
        speciesId = speciesId,
        identifier = name.lowercase(),
        name = name,
        nameEn = name,
        genus = "",
        flavorText = "",
        formName = "Base",
        showdownName = name,
        isDefault = true,
        isMega = false,
        isRegional = false,
        isLegendary = false,
        isMythical = false,
        isParadox = false,
        type1 = t1,
        type2 = t2,
        hp = hp,
        atk = atk,
        defense = def,
        spa = spa,
        spd = spd,
        spe = spe,
        ability1 = ab1,
        ability2 = null,
        hiddenAbility = null,
        spritePath = "",
        shinyPath = "",
    )

    @Test
    fun bronzongLevitateIsImmuneToGround() {
        val levitate = AbilityInfo(26, "levitate", "Levitación", "Levitate", "")
        val engine = TypeEngine(
            game = gen5Game,
            activeTypes = listOf(ground, steel, psychic, ghost, fire, water),
            efficacyMap = mapOf(
                (ground.id to steel.id) to 2.0,
                (fire.id to steel.id) to 2.0,
                (ghost.id to steel.id) to 0.5,
                (ghost.id to psychic.id) to 2.0,
            ),
            abilityModifiers = mapOf(26 to mapOf(ground.id to 0.0)),
        )
        val bronzong = samplePokemon(437, 437, "Bronzong", steel, psychic, ab1 = levitate)
        val multWithLevitate = engine.defensiveMultiplier(ground.id, steel.id, psychic.id, levitate)
        val multNoAbility = engine.defensiveMultiplier(ground.id, steel.id, psychic.id, null)
        assertEquals(0.0, multWithLevitate, 0.0001)
        assertEquals(2.0, multNoAbility, 0.0001)
        assertTrue(engine.defensiveProfile(bronzong, levitate).immunities.contains(ground))
    }

    @Test
    fun gen1PhysicalSpecialSplitUsesType() {
        val engine = TypeEngine(
            game = gen1Game,
            activeTypes = listOf(fire, ground, psychic, ghost),
            efficacyMap = mapOf((ghost.id to psychic.id) to 0.0),
            abilityModifiers = emptyMap(),
        )
        val firePunch = MoveInfo(7, "fire-punch", "Puño Fuego", "Fire Punch", "", fire, "physical", 75, 100, 15)
        val earthquake = MoveInfo(89, "earthquake", "Terremoto", "Earthquake", "", ground, "physical", 100, 100, 10)
        assertEquals("special", engine.effectiveMoveCategory(firePunch))
        assertEquals("physical", engine.effectiveMoveCategory(earthquake))
        assertEquals(0.0, engine.singleTypeMultiplier(ghost.id, psychic.id), 0.0001)
    }

    @Test
    fun teamAnalyzerDetectsCriticalSharedWeakness() {
        val engine = TypeEngine(
            game = gen5Game,
            activeTypes = listOf(ground, steel, fire, water),
            efficacyMap = mapOf(
                (ground.id to steel.id) to 2.0,
                (ground.id to fire.id) to 2.0,
                (water.id to fire.id) to 2.0,
                (water.id to ground.id) to 2.0,
            ),
            abilityModifiers = emptyMap(),
        )
        val analyzer = TeamAnalyzer(gen5Game, engine)
        val team = listOf(
            TeamMember(0, samplePokemon(1, 1, "SteelA", steel, atk = 120, spe = 105)),
            TeamMember(1, samplePokemon(2, 2, "SteelB", steel, spa = 120, spe = 70)),
            TeamMember(2, samplePokemon(3, 3, "FireC", fire, spa = 115, spe = 100)),
        )
        val report = analyzer.analyze(team)
        assertEquals(3, report.weakCounts[ground])
        assertTrue(report.criticalAlerts.any { "Tierra" in it })
        assertEquals("Atacante Físico Rápido", classifyRole(team[0], true))
    }

    @Test
    fun showdownExportAndHeaderParsingWork() {
        val levitate = AbilityInfo(26, "levitate", "Levitación", "Levitate", "")
        val jolly = NatureInfo(13, "jolly", "Alegre", "Jolly", "spe", "spa")
        val surf = MoveInfo(57, "surf", "Surf", "Surf", "", water, "special", 90, 100, 15)
        val member = TeamMember(
            slotIndex = 0,
            pokemon = samplePokemon(503, 503, "Samurott", water, ab1 = levitate),
            activeAbility = levitate,
            nature = jolly,
            moves = listOf(surf),
            item = "Mystic Water",
        )
        val exported = ShowdownCodec.exportShowdown(listOf(member), hasAbilities = true)
        assertTrue(exported.contains("Samurott @ Mystic Water"))
        assertTrue(exported.contains("Ability: Levitate"))
        assertTrue(exported.contains("Jolly Nature"))
        assertTrue(exported.contains("- Surf"))

        val (species, item) = ShowdownCodec.parseSpeciesHeader("Kuro (Rotom-Wash) (F) @ Leftovers")
        assertEquals("Rotom-Wash", species)
        assertEquals("Leftovers", item)
    }

    @Test
    fun shinySpritePlannerNeverMatchesNormalCacheFirst() {
        val primaryShiny = SpriteCandidatePlanner.buildPrimaryCacheKeys(
            relativePath = "official/shiny/6.webp",
            formId = 6,
            speciesId = 6,
            shiny = true,
        )
        assertTrue(primaryShiny.contains("official/shiny/6.webp"))
        assertFalse("Shiny primary keys must NEVER include normal sprite!", primaryShiny.contains("official/6.webp"))

        val allShinyCandidates = SpriteCandidatePlanner.buildLocalCandidates(
            relativePath = "official/shiny/10034.webp",
            formId = 10034,
            speciesId = 6,
            shiny = true,
        )
        val shinyFormIdx = allShinyCandidates.indexOf("official/shiny/10034.webp")
        val shinySpeciesIdx = allShinyCandidates.indexOf("official/shiny/6.webp")
        val normalFallbackIdx = allShinyCandidates.indexOf("official/6.webp")
        assertTrue(shinyFormIdx >= 0 && shinySpeciesIdx > shinyFormIdx)
        assertTrue("Normal fallback must come strictly AFTER all shiny candidates", normalFallbackIdx > shinySpeciesIdx)

        val onlineShiny = SpriteCandidatePlanner.buildOnlineUrls(formId = 10196, speciesId = 6, shiny = true)
        assertTrue(onlineShiny.first().second.contains("/official-artwork/shiny/10196.png"))
        assertTrue(onlineShiny.all { "/shiny/" in it.second })
    }

    @Test
    fun alternateFormCacheKeysNeverHijackedByBaseSpecies() {
        // Exact regression test for Vulpix (37) vs Vulpix Alola (10103) Normal & Shiny:
        val alolaNormalKeys = SpriteCandidatePlanner.buildExactFormLocalKeys(
            relativePath = "official/10103.webp",
            formId = 10103,
            speciesId = 37,
            shiny = false,
        )
        assertTrue(alolaNormalKeys.contains("official/10103.webp"))
        assertFalse("Alola normal cache keys MUST NOT hit cached Base Vulpix (37)!", alolaNormalKeys.contains("official/37.webp"))

        val alolaShinyKeys = SpriteCandidatePlanner.buildExactFormLocalKeys(
            relativePath = "official/shiny/10103.webp",
            formId = 10103,
            speciesId = 37,
            shiny = true,
        )
        assertTrue(alolaShinyKeys.contains("official/shiny/10103.webp"))
        assertFalse("Alola shiny cache keys MUST NOT hit cached Base Vulpix Shiny (37)!", alolaShinyKeys.contains("official/shiny/37.webp"))
        assertFalse("Alola shiny cache keys MUST NOT hit cached Base Vulpix Normal (37)!", alolaShinyKeys.contains("official/37.webp"))
        assertFalse("Alola shiny cache keys MUST NOT hit Alola Normal (10103)!", alolaShinyKeys.contains("official/10103.webp"))

        // Online URLs for Gigamax Charizard (10196) must target 10196 only, never base 6
        val gmaxOnline = SpriteCandidatePlanner.buildExactFormOnlineUrls(formId = 10196, speciesId = 6, shiny = false)
        assertTrue(gmaxOnline.isNotEmpty() && gmaxOnline.all { "/10196.png" in it.second })
    }

    @Test
    fun pokemonFormCategoriesClassifyBaseMegaGmaxRegionalSpecial() {
        val base = samplePokemon(6, 6, "Charizard", fire)
        val mega = base.copy(formId = 10034, identifier = "charizard-mega-x", isDefault = false, isMega = true)
        val gmax = base.copy(formId = 10196, identifier = "charizard-gmax", isDefault = false)
        val regional = base.copy(formId = 10103, identifier = "vulpix-alola", isDefault = false, isRegional = true)
        val special = base.copy(formId = 10008, identifier = "rotom-heat", isDefault = false)

        assertEquals("base", base.formCategory)
        assertEquals("mega", mega.formCategory)
        assertTrue(gmax.isGmax)
        assertEquals("gmax", gmax.formCategory)
        assertEquals("regional", regional.formCategory)
        assertEquals("special", special.formCategory)
    }

    @Test
    fun i18nAutoDetectionAndTranslationsWork() {
        assertEquals("pt_BR", KuroI18n.detectDeviceLanguage("pt-BR"))
        assertEquals("pt_BR", KuroI18n.detectDeviceLanguage("pt_PT"))
        assertEquals("en", KuroI18n.detectDeviceLanguage("en-US"))
        assertEquals("es", KuroI18n.detectDeviceLanguage("es-MX"))
        assertEquals("es", KuroI18n.detectDeviceLanguage("ja-JP"))

        assertEquals("pt_BR", KuroI18n.resolveLanguage("auto", "pt-BR"))
        assertEquals("en", KuroI18n.resolveLanguage("en", "pt-BR"))
        assertEquals("pt_BR", KuroI18n.resolveLanguage("pt_BR", "en-US"))

        assertEquals("Fogo", KuroI18n.localizeTypeName("fire", "Fuego", "Fire", "pt_BR"))
        assertEquals("Fire", KuroI18n.localizeTypeName("fire", "Fuego", "Fire", "en"))
        assertEquals("Fuego", KuroI18n.localizeTypeName("fire", "Fuego", "Fire", "es"))

        assertEquals("Firme", KuroI18n.localizeNatureName("adamant", "Firme", "Adamant", "pt_BR"))
        assertEquals("Adamant", KuroI18n.localizeNatureName("adamant", "Firme", "Adamant", "en"))

        assertEquals("Alolan Form", KuroI18n.localizeFormName("Forma de Alola", "en"))
        assertEquals("Gigantamax", KuroI18n.localizeFormName("Forma Gigamax", "pt_BR"))

        assertEquals("Geração V — Unova", KuroI18n.localizeGenerationMeta(5, false, "pt_BR").first)
        assertEquals("Generation V — Unova", KuroI18n.localizeGenerationMeta(5, false, "en").first)
        assertEquals("Equipes", KuroI18n.strings("pt_BR").navTeams)
        assertEquals("Teams", KuroI18n.strings("en").navTeams)

        assertEquals("Physical", KuroI18n.localizeMoveCategory("physical", "en"))
        assertEquals("Status", KuroI18n.localizeMoveCategory("status", "pt_BR"))
        assertEquals("Estado", KuroI18n.localizeMoveCategory("status", "es"))
        assertEquals("Lv. 15", KuroI18n.localizeLevelDisplay("level-up", 15, "en"))
        assertEquals("Ovo", KuroI18n.localizeLevelDisplay("egg", 0, "pt_BR"))
        assertEquals("Egg", KuroI18n.localizeLevelDisplay("egg", 0, "en"))
    }

    @Test
    fun primaryEffectsAndMoveEffectChancePreferEffectText() {
        val quickClaw = ItemInfo(
            id = 194,
            identifier = "quick-claw",
            name = "Garra Rápida",
            nameEn = "Quick Claw",
            categoryKey = "held_battle",
            effectText = "20% de probabilidad de atacar primero dentro de su rango de prioridad.",
            description = "Permite atacar primero en ocasiones.",
            flingPower = 80,
            cost = 4000,
            debutGenerationId = 2,
        )
        assertEquals(quickClaw.effectText, quickClaw.primaryEffect)

        val fallbackItem = quickClaw.copy(effectText = "   ")
        assertEquals(fallbackItem.description, fallbackItem.primaryEffect)

        val firePunch = MoveInfo(
            id = 7,
            identifier = "fire-punch",
            name = "Puño Fuego",
            nameEn = "Fire Punch",
            description = "Puñetazo ardiente. Puede quemar.",
            typeInfo = fire,
            category = "physical",
            power = 75,
            accuracy = 100,
            pp = 15,
            priority = 0,
            effectChance = 10,
            effectText = "10% de quemar al objetivo.",
        )
        assertEquals(10, firePunch.effectChance)
        assertEquals("10% de quemar al objetivo.", firePunch.primaryEffect)
        assertEquals(firePunch.description, firePunch.copy(effectText = "").primaryEffect)

        val stench = AbilityInfo(
            id = 1,
            identifier = "stench",
            name = "Hedor",
            nameEn = "Stench",
            description = "Puede hacer retroceder al objetivo.",
            effectText = "Añade un 10% de probabilidad de hacer retroceder al objetivo al infligir daño directo.",
        )
        assertEquals(stench.effectText, stench.primaryEffect)
        assertEquals(stench.description, stench.copy(effectText = "  ").primaryEffect)
    }

    @Test
    fun localizeItemCategoryAndStatShortHaveFullParity() {
        val categories = listOf("all", "held_battle", "berries", "evolution", "medicine", "balls", "training")
        val langs = listOf("es", "pt_BR", "en")

        for (lang in langs) {
            for (cat in categories) {
                val localized = KuroI18n.localizeItemCategory(cat, lang)
                assertTrue("Empty label for $cat ($lang)", localized.isNotBlank())
                if (cat != "all") {
                    assertTrue("Unlocalized category $cat ($lang)", localized != cat)
                }
            }
        }

        assertEquals("Combate", KuroI18n.localizeItemCategory("held_battle", "es"))
        assertEquals("Bayas", KuroI18n.localizeItemCategory("berries", "es"))
        assertEquals("Evolución", KuroI18n.localizeItemCategory("evolution", "es"))
        assertEquals("Medicina", KuroI18n.localizeItemCategory("medicine", "es"))
        assertEquals("Poké Balls", KuroI18n.localizeItemCategory("balls", "es"))
        assertEquals("Entrenamiento", KuroI18n.localizeItemCategory("training", "es"))
        assertEquals("Todos", KuroI18n.localizeItemCategory("all", "es"))

        assertEquals("Frutas (Berries)", KuroI18n.localizeItemCategory("berries", "pt_BR"))
        assertEquals("Evolução", KuroI18n.localizeItemCategory("evolution", "pt_BR"))
        assertEquals("Poké Bolas", KuroI18n.localizeItemCategory("balls", "pt_BR"))
        assertEquals("Treino", KuroI18n.localizeItemCategory("training", "pt_BR"))

        assertEquals("All", KuroI18n.localizeItemCategory("all", "en"))
        assertEquals("Battle / Held", KuroI18n.localizeItemCategory("held_battle", "en"))
        assertEquals("Berries", KuroI18n.localizeItemCategory("berries", "en"))
        assertEquals("Evolution", KuroI18n.localizeItemCategory("evolution", "en"))
        assertEquals("Medicine", KuroI18n.localizeItemCategory("medicine", "en"))
        assertEquals("Poké Balls", KuroI18n.localizeItemCategory("balls", "en"))
        assertEquals("Training", KuroI18n.localizeItemCategory("training", "en"))

        assertEquals("HP", KuroI18n.localizeStatShort("hp", "en"))
        assertEquals("Atk", KuroI18n.localizeStatShort("atk", "en"))
        assertEquals("Def", KuroI18n.localizeStatShort("def", "en"))
        assertEquals("Sp.Atk", KuroI18n.localizeStatShort("spa", "en"))
        assertEquals("Sp.Def", KuroI18n.localizeStatShort("spd", "en"))
        assertEquals("Spe", KuroI18n.localizeStatShort("spe", "en"))
        assertEquals("", KuroI18n.localizeStatShort(null, "en"))

        for (lang in listOf("es", "pt_BR")) {
            assertEquals("PS", KuroI18n.localizeStatShort("hp", lang))
            assertEquals("Atq", KuroI18n.localizeStatShort("atk", lang))
            assertEquals("Def", KuroI18n.localizeStatShort("def", lang))
            assertEquals("At.Esp", KuroI18n.localizeStatShort("spa", lang))
            assertEquals("Def.Esp", KuroI18n.localizeStatShort("spd", lang))
            assertEquals("Vel", KuroI18n.localizeStatShort("spe", lang))
            assertEquals("", KuroI18n.localizeStatShort(null, lang))
        }
    }
}
