package com.kurodex.app.data

import android.content.ContentValues
import android.database.Cursor
import android.database.sqlite.SQLiteDatabase
import com.kurodex.app.domain.engine.TypeEngine
import com.kurodex.app.domain.i18n.KuroI18n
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
import com.kurodex.app.domain.repository.PokedexDataSource
import org.json.JSONArray
import org.json.JSONObject
import java.text.Normalizer
import java.time.Instant

const val ALL_GAMES_ID = 0
const val LATEST_MAINLINE_GAME_ID = 20

private val GENERATION_CANONICAL_GAME_IDS: Map<Int, Int> = mapOf(
    1 to 2,
    2 to 4,
    3 to 6,
    4 to 9,
    5 to 11,
    6 to 14,
    7 to 16,
    8 to 17,
    9 to 20,
)

private val GENERATION_LABELS: Map<Int, Triple<String, String, String>> = mapOf(
    1 to Triple("Generación I — Kanto", "Gen I", "Kanto (Gen I)"),
    2 to Triple("Generación II — Johto", "Gen II", "Johto (Gen II)"),
    3 to Triple("Generación III — Hoenn", "Gen III", "Hoenn (Gen III)"),
    4 to Triple("Generación IV — Sinnoh", "Gen IV", "Sinnoh (Gen IV)"),
    5 to Triple("Generación V — Teselia", "Gen V", "Teselia (Gen V)"),
    6 to Triple("Generación VI — Kalos", "Gen VI", "Kalos (Gen VI)"),
    7 to Triple("Generación VII — Alola", "Gen VII", "Alola (Gen VII)"),
    8 to Triple("Generación VIII — Galar", "Gen VIII", "Galar (Gen VIII)"),
    9 to Triple("Generación IX — Paldea", "Gen IX", "Paldea (Gen IX)"),
)

val GLOBAL_CATALOG_GAME = GameContext(
    id = ALL_GAMES_ID,
    versionGroupId = 25,
    name = "Todos los Pokémon (Enciclopedia Global)",
    shortName = "Enciclopedia Global",
    regionTitle = "Enciclopedia Global (Gen I–IX)",
    generationId = 9,
    maxSpeciesId = 1025,
    hasAbilities = true,
    hasPhysicalSpecialSplit = true,
    hasFairyType = true,
    hasMegas = true,
    regionalPokedexId = null,
    isGlobalCatalog = true,
)

private val COMBINING_MARKS_REGEX = Regex("\\p{InCombiningDiacriticalMarks}+")

private val REGIONAL_ONLY_EVOLUTIONS: Map<Int, String> = mapOf(
    862 to "galar",          // Obstagoon <- Linoone (Galar)
    863 to "galar",          // Perrserker <- Meowth (Galar)
    864 to "galar",          // Cursola <- Corsola (Galar)
    865 to "galar",          // Sirfetch'd <- Farfetch'd (Galar)
    866 to "galar",          // Mr. Rime <- Mr. Mime (Galar)
    867 to "galar",          // Runerigus <- Yamask (Galar)
    902 to "white-striped",  // Basculegion <- Basculin (Raya Blanca)
    903 to "hisui",          // Sneasler <- Sneasel (Hisui)
    904 to "hisui",          // Overqwil <- Qwilfish (Hisui)
    980 to "paldea",         // Clodsire <- Wooper (Paldea)
)

private val BASE_EVOS_HIDDEN_FOR_REGION: Map<String, Set<Int>> = mapOf(
    "galar" to setOf(53, 563),
    "hisui" to setOf(461),
    "paldea" to setOf(195),
)

private val REGIONAL_EVO_DETAIL_OVERRIDES: Map<Pair<String, Int>, String> = mapOf(
    ("alola" to 26) to "Piedra Trueno (Alola)",
    ("alola" to 28) to "Piedra Hielo",
    ("alola" to 38) to "Piedra Hielo",
    ("alola" to 53) to "Amistad",
    ("alola" to 103) to "Piedra Hoja (Alola)",
    ("alola" to 105) to "Nv. 28 · Noche (Alola)",
    ("galar" to 80) to "Brazal Galanuez",
    ("galar" to 110) to "Nv. 35 (Galar)",
    ("galar" to 199) to "Corona Galanuez",
    ("galar" to 555) to "Piedra Hielo",
    ("hisui" to 59) to "Piedra Fuego",
    ("hisui" to 101) to "Piedra Hoja",
    ("hisui" to 157) to "Nv. 36 (Hisui)",
    ("hisui" to 503) to "Nv. 36 (Hisui)",
    ("hisui" to 549) to "Piedra Solar (Hisui)",
    ("hisui" to 628) to "Nv. 54 (Hisui)",
    ("hisui" to 705) to "Nv. 40 (Hisui)",
    ("hisui" to 713) to "Nv. 37 (Hisui)",
    ("hisui" to 724) to "Nv. 36 (Hisui)",
)

private val BASE_EVO_DETAIL_OVERRIDES: Map<Int, String> = mapOf(
    28 to "Nv. 22",
    38 to "Piedra Fuego",
    53 to "Nv. 28",
    80 to "Nv. 37",
    199 to "Intercambio · Roca del Rey",
    555 to "Nv. 35",
)

fun normalizeSearch(text: String): String {
    val decomposed = Normalizer.normalize(text.trim().lowercase(), Normalizer.Form.NFD)
    return COMBINING_MARKS_REGEX.replace(decomposed, "")
}

class PokedexRepository(
    private val db: SQLiteDatabase,
    initialLangCode: String = "es",
) : PokedexDataSource {
    private val lock = Any()
    @Volatile
    private var activeLang: String = initialLangCode
    private val gamesCache = LinkedHashMap<Int, GameContext>()
    private val typesCache = LinkedHashMap<Int, TypeInfo>()
    private val abilitiesCache = LinkedHashMap<Int, AbilityInfo>()
    private var abilityModsCache: Map<Int, Map<Int, Double>>? = null
    private var naturesCache: List<NatureInfo>? = null
    private val typeEngines = LinkedHashMap<Int, TypeEngine>()
    private var hasMoveI18nCols: Boolean = false
    private var hasMoveEffectCols: Boolean = false
    private var hasMoveGenEffectChanceCol: Boolean = false
    private var hasAbilityDescEnCol: Boolean = false
    private var hasAbilityPtBrCols: Boolean = false
    private var hasAbilityEffectCols: Boolean = false
    private var hasSpeciesI18nCols: Boolean = false
    private var hasI18nLookupTable: Boolean = false
    private var hasItemsTable: Boolean = false
    private val evoI18nCache = HashMap<String, Pair<String, String>>()
    private val encI18nCache = HashMap<String, Pair<String, String>>()

    init {
        ensureSchemaMigrations()
        detectOptionalI18nColumns()
        reloadStaticCaches()
    }

    private fun detectOptionalI18nColumns() {
        val moveCols = mutableSetOf<String>()
        db.rawQuery("PRAGMA table_info(moves)", null).use { c ->
            val idx = c.getColumnIndex("name")
            while (c.moveToNext()) if (idx >= 0) moveCols.add(c.getString(idx))
        }
        hasMoveI18nCols = setOf("name_pt_br", "description_en", "description_pt_br").all { it in moveCols }
        hasMoveEffectCols = setOf("effect_es", "effect_en", "effect_pt_br").all { it in moveCols }

        val moveGenCols = mutableSetOf<String>()
        db.rawQuery("PRAGMA table_info(move_gen_data)", null).use { c ->
            val idx = c.getColumnIndex("name")
            while (c.moveToNext()) if (idx >= 0) moveGenCols.add(c.getString(idx))
        }
        hasMoveGenEffectChanceCol = "effect_chance" in moveGenCols

        val abCols = mutableSetOf<String>()
        db.rawQuery("PRAGMA table_info(abilities)", null).use { c ->
            val idx = c.getColumnIndex("name")
            while (c.moveToNext()) if (idx >= 0) abCols.add(c.getString(idx))
        }
        hasAbilityDescEnCol = "description_en" in abCols
        hasAbilityPtBrCols = setOf("name_pt_br", "description_pt_br").all { it in abCols }
        hasAbilityEffectCols = setOf("effect_es", "effect_en", "effect_pt_br").all { it in abCols }

        val spCols = mutableSetOf<String>()
        db.rawQuery("PRAGMA table_info(pokemon_species)", null).use { c ->
            val idx = c.getColumnIndex("name")
            while (c.moveToNext()) if (idx >= 0) spCols.add(c.getString(idx))
        }
        hasSpeciesI18nCols = setOf("genus_en", "genus_pt_br", "flavor_text_en", "flavor_text_pt_br").all { it in spCols }

        hasI18nLookupTable = db.rawQuery(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'i18n_lookup'",
            null,
        ).use { it.moveToFirst() }

        hasItemsTable = db.rawQuery(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'items'",
            null,
        ).use { it.moveToFirst() }
    }

    private fun resolveEffectLocalized(
        effectEs: String?,
        effectEn: String?,
        effectPt: String?,
        lang: String,
    ): String = when (lang) {
        "en" -> effectEn?.takeIf { it.isNotBlank() }
            ?: effectEs?.takeIf { it.isNotBlank() }
            ?: ""
        "pt_BR" -> effectPt?.takeIf { it.isNotBlank() }
            ?: effectEn?.takeIf { it.isNotBlank() }
            ?: effectEs?.takeIf { it.isNotBlank() }
            ?: ""
        else -> effectEs?.takeIf { it.isNotBlank() }
            ?: effectEn?.takeIf { it.isNotBlank() }
            ?: ""
    }

    private fun resolveAbilityLocalized(
        nameEs: String,
        nameEn: String,
        descEs: String,
        descEn: String?,
        namePt: String?,
        descPt: String?,
        lang: String,
    ): Pair<String, String> = when (lang) {
        "en" -> nameEn.ifBlank { nameEs } to (descEn?.takeIf { it.isNotBlank() } ?: descEs)
        "pt_BR" -> (namePt?.takeIf { it.isNotBlank() } ?: nameEn.ifBlank { nameEs }) to
            (descPt?.takeIf { it.isNotBlank() } ?: descEs)
        else -> nameEs to descEs
    }

    private fun localizeEvoDetail(detailEs: String, lang: String): String {
        if (detailEs.isBlank() || lang == "es") return detailEs
        val pair = evoI18nCache[detailEs]
        if (pair != null) return if (lang == "pt_BR") pair.first else pair.second
        if (lang == "en" && detailEs.startsWith("Nv. ")) return "Lv. " + detailEs.removePrefix("Nv. ")
        return detailEs
    }

    private fun localizeEncounterMethod(methodEn: String, lang: String): String {
        if (methodEn.isBlank() || lang == "en") return methodEn
        val pair = encI18nCache[methodEn]
        if (pair != null) return if (lang == "es") pair.first else pair.second
        return methodEn
    }

    private fun resolveMoveLocalized(
        nameEs: String,
        nameEn: String,
        descEs: String,
        namePt: String?,
        descEn: String?,
        descPt: String?,
        lang: String,
    ): Pair<String, String> = when (lang) {
        "en" -> nameEn.ifBlank { nameEs } to (descEn?.takeIf { it.isNotBlank() } ?: descEs)
        "pt_BR" -> (namePt?.takeIf { it.isNotBlank() } ?: nameEn.ifBlank { nameEs }) to
            (descPt?.takeIf { it.isNotBlank() } ?: descEn?.takeIf { it.isNotBlank() } ?: descEs)
        else -> nameEs to descEs
    }

    override fun setLanguage(langCode: String) {
        synchronized(lock) {
            if (activeLang != langCode) {
                activeLang = langCode
                reloadStaticCaches()
            }
        }
    }

    private fun ensureSchemaMigrations() = synchronized(lock) {
        val existingCols = mutableSetOf<String>()
        db.rawQuery("PRAGMA table_info(user_tracker)", null).use { c ->
            val nameIdx = c.getColumnIndex("name")
            while (c.moveToNext()) {
                if (nameIdx >= 0) existingCols.add(c.getString(nameIdx))
            }
        }
        val additions = listOf(
            "level" to "INTEGER NOT NULL DEFAULT 50",
            "ability_id" to "INTEGER REFERENCES abilities(id)",
            "nature_id" to "INTEGER REFERENCES natures(id)",
            "item" to "TEXT NOT NULL DEFAULT ''",
            "move_ids_json" to "TEXT NOT NULL DEFAULT '[]'",
        )
        db.beginTransaction()
        try {
            for ((col, def) in additions) {
                if (col !in existingCols) {
                    db.execSQL("ALTER TABLE user_tracker ADD COLUMN $col $def")
                }
            }
            db.execSQL(
                """
                CREATE TABLE IF NOT EXISTS tracker_profiles (
                    profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    base_game_id INTEGER NOT NULL DEFAULT 0,
                    notes TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                )
                """.trimIndent()
            )
            db.execSQL(
                """
                CREATE TABLE IF NOT EXISTS profile_tracker (
                    profile_id INTEGER NOT NULL REFERENCES tracker_profiles(profile_id) ON DELETE CASCADE,
                    form_id INTEGER NOT NULL REFERENCES pokemon_forms(id),
                    caught INTEGER NOT NULL DEFAULT 0,
                    shiny_caught INTEGER NOT NULL DEFAULT 0,
                    nickname TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    level INTEGER NOT NULL DEFAULT 50,
                    ability_id INTEGER REFERENCES abilities(id),
                    nature_id INTEGER REFERENCES natures(id),
                    item TEXT NOT NULL DEFAULT '',
                    move_ids_json TEXT NOT NULL DEFAULT '[]',
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (profile_id, form_id)
                )
                """.trimIndent()
            )
            db.execSQL(
                "CREATE INDEX IF NOT EXISTS idx_profile_tracker_prof ON profile_tracker(profile_id, caught, shiny_caught)"
            )
            val count = db.rawQuery("SELECT COUNT(*) FROM tracker_profiles", null).use { c ->
                if (c.moveToFirst()) c.getInt(0) else 0
            }
            if (count == 0) {
                val now = Instant.now().toString()
                val cv = ContentValues().apply {
                    put("name", "Mi Partida Principal")
                    put("base_game_id", ALL_GAMES_ID)
                    put("notes", "Progreso personalizable (original o HackROM)")
                    put("updated_at", now)
                }
                db.insert("tracker_profiles", null, cv)
            }
            db.setTransactionSuccessful()
        } finally {
            db.endTransaction()
        }
    }

    private fun reloadStaticCaches() = synchronized(lock) {
        gamesCache.clear()
        typesCache.clear()
        abilitiesCache.clear()
        abilityModsCache = null
        naturesCache = null
        typeEngines.clear()

        db.rawQuery(
            """
            SELECT id, version_group_id, name, short_name, region_title,
                   generation_id, max_species_id, has_abilities,
                   has_physical_special_split, has_fairy_type, has_megas,
                   regional_pokedex_id
            FROM games
            ORDER BY id
            """.trimIndent(),
            null,
        ).use { c ->
            while (c.moveToNext()) {
                val id = c.getInt(0)
                gamesCache[id] = GameContext(
                    id = id,
                    versionGroupId = c.getInt(1),
                    name = c.getString(2),
                    shortName = c.getString(3),
                    regionTitle = c.getString(4),
                    generationId = c.getInt(5),
                    maxSpeciesId = c.getInt(6),
                    hasAbilities = c.getInt(7) != 0,
                    hasPhysicalSpecialSplit = c.getInt(8) != 0,
                    hasFairyType = c.getInt(9) != 0,
                    hasMegas = c.getInt(10) != 0,
                    regionalPokedexId = if (c.isNull(11)) null else c.getInt(11),
                )
            }
        }

        val lang = activeLang
        db.rawQuery(
            "SELECT id, identifier, name, name_en, color_hex, is_special_pre_gen4 FROM types ORDER BY id",
            null,
        ).use { c ->
            while (c.moveToNext()) {
                val id = c.getInt(0)
                val ident = c.getString(1)
                val nameEs = c.getString(2)
                val nameEn = c.getString(3)
                typesCache[id] = TypeInfo(
                    id = id,
                    identifier = ident,
                    name = KuroI18n.localizeTypeName(ident, nameEs, nameEn, lang),
                    nameEn = nameEn,
                    colorHex = c.getString(4),
                    isSpecialPreGen4 = c.getInt(5) != 0,
                )
            }
        }

        val abCols = buildList {
            add("id"); add("identifier"); add("name"); add("name_en"); add("description")
            if (hasAbilityDescEnCol) add("description_en")
            if (hasAbilityPtBrCols) { add("name_pt_br"); add("description_pt_br") }
            if (hasAbilityEffectCols) { add("effect_es"); add("effect_en"); add("effect_pt_br") }
        }.joinToString(", ")
        db.rawQuery("SELECT $abCols FROM abilities ORDER BY id", null).use { c ->
            while (c.moveToNext()) {
                val id = c.getInt(0)
                val nameEs = c.getString(2)
                val nameEn = c.getString(3)
                val descEs = c.getString(4) ?: ""
                var col = 5
                val descEn = if (hasAbilityDescEnCol) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val namePt = if (hasAbilityPtBrCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val descPt = if (hasAbilityPtBrCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effEs = if (hasAbilityEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effEn = if (hasAbilityEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effPt = if (hasAbilityEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; v } else null
                val (abName, abDesc) = resolveAbilityLocalized(nameEs, nameEn, descEs, descEn, namePt, descPt, lang)
                val abEffect = resolveEffectLocalized(effEs, effEn, effPt, lang)
                abilitiesCache[id] = AbilityInfo(
                    id = id,
                    identifier = c.getString(1),
                    name = abName,
                    nameEn = nameEn,
                    description = abDesc,
                    effectText = abEffect,
                )
            }
        }

        evoI18nCache.clear()
        encI18nCache.clear()
        if (hasI18nLookupTable) {
            db.rawQuery("SELECT category, key_text, text_es, text_pt_br, text_en FROM i18n_lookup", null).use { c ->
                while (c.moveToNext()) {
                    val cat = c.getString(0)
                    val key = c.getString(1)
                    if (cat == "evo") {
                        evoI18nCache[key] = c.getString(3) to c.getString(4)
                    } else if (cat == "encounter_method") {
                        encI18nCache[key] = c.getString(2) to c.getString(3)
                    }
                }
            }
        }
    }

    private fun globalCatalogGame(): GameContext {
        val (fullName, shortName, regionTitle) = KuroI18n.localizeGenerationMeta(0, isGlobal = true, langCode = activeLang)
        return GLOBAL_CATALOG_GAME.copy(
            name = fullName,
            shortName = shortName,
            regionTitle = regionTitle,
        )
    }

    override fun listGenerations(includeGlobal: Boolean): List<GameContext> {
        val result = mutableListOf<GameContext>()
        if (includeGlobal) result.add(globalCatalogGame())
        for (genId in 1..9) {
            val canonicalId = GENERATION_CANONICAL_GAME_IDS[genId] ?: continue
            val base = gamesCache[canonicalId] ?: continue
            val (fullName, shortName, regionTitle) = KuroI18n.localizeGenerationMeta(genId, isGlobal = false, langCode = activeLang)
            val maxSp = if (genId == 8) 905 else base.maxSpeciesId
            result.add(
                GameContext(
                    id = base.id,
                    versionGroupId = base.versionGroupId,
                    name = fullName,
                    shortName = shortName,
                    regionTitle = regionTitle,
                    generationId = genId,
                    maxSpeciesId = maxSp,
                    hasAbilities = base.hasAbilities,
                    hasPhysicalSpecialSplit = base.hasPhysicalSpecialSplit,
                    hasFairyType = base.hasFairyType,
                    hasMegas = base.hasMegas,
                    regionalPokedexId = base.regionalPokedexId,
                    isGlobalCatalog = false,
                )
            )
        }
        return result
    }

    override fun getGenerationContext(generationId: Int): GameContext {
        return listGenerations(includeGlobal = false).firstOrNull { it.generationId == generationId }
            ?: globalCatalogGame()
    }

    override fun getGame(gameId: Int): GameContext {
        if (gameId == ALL_GAMES_ID) return globalCatalogGame()
        for ((genId, canonicalId) in GENERATION_CANONICAL_GAME_IDS) {
            if (gameId == canonicalId) return getGenerationContext(genId)
        }
        return gamesCache[gameId] ?: globalCatalogGame()
    }

    override fun getGenerationsForSpecies(speciesId: Int): List<GameContext> {
        val debutGen = db.rawQuery(
            "SELECT debut_generation_id FROM pokemon_species WHERE id = ?",
            arrayOf(speciesId.toString()),
        ).use { c ->
            if (c.moveToFirst()) c.getInt(0) else 1
        }
        return listGenerations(includeGlobal = false).filter { g ->
            g.generationId >= debutGen && speciesId <= g.maxSpeciesId
        }
    }

    override fun getGenerationsForForm(formId: Int, speciesId: Int): List<GameContext> {
        val availGens = getGenerationsForSpecies(speciesId)
        if (availGens.isEmpty()) return listOf(getGenerationContext(9))

        var ident = ""
        var isMega = false
        var debut = 1
        db.rawQuery(
            "SELECT identifier, is_mega, debut_generation_id FROM pokemon_forms WHERE id = ?",
            arrayOf(formId.toString()),
        ).use { c ->
            if (c.moveToFirst()) {
                ident = c.getString(0) ?: ""
                isMega = c.getInt(1) != 0
                debut = c.getInt(2)
            }
        }

        val presentGens = mutableSetOf<Int>()
        db.rawQuery(
            "SELECT generation_id FROM pokemon_gen_data WHERE form_id = ?",
            arrayOf(formId.toString()),
        ).use { c ->
            while (c.moveToNext()) presentGens.add(c.getInt(0))
        }

        var filtered = availGens.filter { g ->
            g.generationId >= debut && (presentGens.isEmpty() || g.generationId in presentGens)
        }
        if (isMega) {
            val megaOnly = filtered.filter { it.hasMegas }
            if (megaOnly.isNotEmpty()) filtered = megaOnly
        } else if ("-gmax" in ident || "-eternamax" in ident) {
            val g8 = filtered.filter { it.generationId == 8 }
            if (g8.isNotEmpty()) filtered = g8
        }
        return filtered.ifEmpty { availGens }
    }

    override fun getLatestGenerationForForm(formId: Int, speciesId: Int): GameContext {
        val availGens = getGenerationsForSpecies(speciesId)
        if (availGens.isEmpty()) return getGenerationContext(9)

        db.rawQuery(
            "SELECT identifier, is_default, is_mega, debut_generation_id FROM pokemon_forms WHERE id = ?",
            arrayOf(formId.toString()),
        ).use { c ->
            if (c.moveToFirst()) {
                val ident = c.getString(0) ?: ""
                val isMega = c.getInt(2) != 0
                val debut = c.getInt(3)
                if (isMega) {
                    val megaGens = availGens.filter { it.hasMegas && it.generationId >= debut }
                    if (megaGens.isNotEmpty()) return megaGens.last()
                }
                if ("-gmax" in ident || "-eternamax" in ident) {
                    availGens.firstOrNull { it.generationId == 8 }?.let { return it }
                }
                val validGens = availGens.filter { it.generationId >= debut }
                if (validGens.isNotEmpty()) return validGens.last()
            }
        }
        return availGens.last()
    }

    override fun getLatestGameWithLearnset(formId: Int, speciesId: Int): GameContext? {
        val availGens = getGenerationsForSpecies(speciesId)
        if (availGens.isEmpty()) return null
        val gensWithMoves = mutableSetOf<Int>()
        db.rawQuery(
            """
            SELECT DISTINCT g.generation_id
            FROM learnsets l
            INNER JOIN games g ON g.version_group_id = l.version_group_id
            WHERE l.form_id = ?
            """.trimIndent(),
            arrayOf(formId.toString()),
        ).use { c ->
            while (c.moveToNext()) gensWithMoves.add(c.getInt(0))
        }
        return availGens.asReversed().firstOrNull { it.generationId in gensWithMoves }
            ?: availGens.last()
    }

    override fun listTypes(generationId: Int): List<TypeInfo> {
        val result = mutableListOf<TypeInfo>()
        db.rawQuery(
            "SELECT id FROM types WHERE debut_generation_id <= ? ORDER BY id",
            arrayOf(generationId.toString()),
        ).use { c ->
            while (c.moveToNext()) {
                typesCache[c.getInt(0)]?.let { result.add(it) }
            }
        }
        return result
    }

    private fun getTypeChart(generationId: Int): Map<Pair<Int, Int>, Double> {
        val map = HashMap<Pair<Int, Int>, Double>()
        db.rawQuery(
            "SELECT attacking_type_id, defending_type_id, multiplier FROM type_efficacy WHERE generation_id = ?",
            arrayOf(generationId.toString()),
        ).use { c ->
            while (c.moveToNext()) {
                map[c.getInt(0) to c.getInt(1)] = c.getDouble(2)
            }
        }
        return map
    }

    private fun getAbilityModifiers(): Map<Int, Map<Int, Double>> = synchronized(lock) {
        abilityModsCache?.let { return it }
        val mods = HashMap<Int, MutableMap<Int, Double>>()
        db.rawQuery("SELECT ability_id, attacking_type_id, multiplier FROM ability_modifiers", null).use { c ->
            while (c.moveToNext()) {
                val abId = c.getInt(0)
                mods.getOrPut(abId) { HashMap() }[c.getInt(1)] = c.getDouble(2)
            }
        }
        abilityModsCache = mods
        mods
    }

    override fun getTypeEngine(gameId: Int): TypeEngine = synchronized(lock) {
        typeEngines[gameId]?.let { return it }
        val game = getGame(gameId)
        val engine = TypeEngine(
            game = game,
            activeTypes = listTypes(game.generationId),
            efficacyMap = getTypeChart(game.generationId),
            abilityModifiers = getAbilityModifiers(),
        )
        typeEngines[gameId] = engine
        engine
    }

    override fun listNatures(
        search: String,
        increasedStat: String?,
        decreasedStat: String?,
        neutralOnly: Boolean,
    ): List<NatureInfo> {
        val base = synchronized(lock) {
            naturesCache ?: run {
                val lang = activeLang
                val list = mutableListOf<NatureInfo>()
                db.rawQuery(
                    "SELECT id, identifier, name, name_en, increased_stat, decreased_stat FROM natures ORDER BY name",
                    null,
                ).use { c ->
                    while (c.moveToNext()) {
                        val ident = c.getString(1)
                        val nameEs = c.getString(2)
                        val nameEn = c.getString(3)
                        list.add(
                            NatureInfo(
                                id = c.getInt(0),
                                identifier = ident,
                                name = KuroI18n.localizeNatureName(ident, nameEs, nameEn, lang),
                                nameEn = nameEn,
                                increasedStat = if (c.isNull(4)) null else c.getString(4),
                                decreasedStat = if (c.isNull(5)) null else c.getString(5),
                            )
                        )
                    }
                }
                if (lang != "es") list.sortBy { normalizeSearch(it.name) }
                naturesCache = list
                list
            }
        }

        val norm = normalizeSearch(search)
        if (norm.isEmpty() && increasedStat == null && decreasedStat == null && !neutralOnly) {
            return base
        }
        val lang = activeLang
        return base.filter { nat ->
            if (neutralOnly && !nat.isNeutral) return@filter false
            if (increasedStat != null && nat.increasedStat != increasedStat) return@filter false
            if (decreasedStat != null && nat.decreasedStat != decreasedStat) return@filter false
            if (norm.isNotEmpty()) {
                val haystack = buildString {
                    append(nat.name).append(' ')
                    append(nat.nameEn).append(' ')
                    append(nat.identifier).append(' ')
                    append(KuroI18n.localizeNatureSummary(nat.increasedStat, nat.decreasedStat, lang)).append(' ')
                    append(KuroI18n.localizeStatShort(nat.increasedStat, lang)).append(' ')
                    append(KuroI18n.localizeStatShort(nat.decreasedStat, lang)).append(' ')
                    if (nat.isNeutral) append("neutra neutral")
                }
                if (norm !in normalizeSearch(haystack)) return@filter false
            }
            true
        }
    }

    private fun parseIntListJson(raw: String?): List<Int> {
        if (raw.isNullOrBlank()) return emptyList()
        return runCatching {
            val arr = JSONArray(raw)
            List(arr.length()) { arr.getInt(it) }
        }.getOrDefault(emptyList())
    }

    private fun cursorToPokemonForm(c: Cursor, hasAbilities: Boolean): PokemonForm {
        val t1 = typesCache[c.getInt(15)] ?: typesCache.values.first()
        val t2 = if (c.isNull(16)) null else typesCache[c.getInt(16)]
        val ab1 = if (hasAbilities && !c.isNull(23)) abilitiesCache[c.getInt(23)] else null
        val ab2 = if (hasAbilities && !c.isNull(24)) abilitiesCache[c.getInt(24)] else null
        val abh = if (hasAbilities && !c.isNull(25)) abilitiesCache[c.getInt(25)] else null
        val moveIds = parseIntListJson(if (c.isNull(43)) "[]" else c.getString(43))

        val lang = activeLang
        val nameEs = c.getString(3)
        val nameEn = c.getString(4)
        val genusEs = c.getString(5) ?: ""
        val flavorEs = c.getString(6) ?: ""
        val rawFormName = c.getString(7) ?: "Base"
        val genus = if (hasSpeciesI18nCols && c.columnCount >= 48) {
            when (lang) {
                "en" -> c.getString(44)?.takeIf { it.isNotBlank() } ?: genusEs
                "pt_BR" -> c.getString(45)?.takeIf { it.isNotBlank() } ?: genusEs
                else -> genusEs
            }
        } else genusEs
        val flavor = if (hasSpeciesI18nCols && c.columnCount >= 48) {
            when (lang) {
                "en" -> c.getString(46)?.takeIf { it.isNotBlank() } ?: flavorEs
                "pt_BR" -> c.getString(47)?.takeIf { it.isNotBlank() } ?: flavorEs
                else -> flavorEs
            }
        } else flavorEs

        return PokemonForm(
            formId = c.getInt(0),
            speciesId = c.getInt(1),
            identifier = c.getString(2),
            name = if (lang == "en" && nameEn.isNotBlank()) nameEn else nameEs,
            nameEn = nameEn,
            genus = genus,
            flavorText = flavor,
            formName = KuroI18n.localizeFormName(rawFormName, lang),
            showdownName = c.getString(8),
            isDefault = c.getInt(9) != 0,
            isMega = c.getInt(10) != 0,
            isRegional = c.getInt(11) != 0,
            isLegendary = c.getInt(12) != 0,
            isMythical = c.getInt(13) != 0,
            isParadox = c.getInt(14) != 0,
            type1 = t1,
            type2 = t2,
            hp = c.getInt(17),
            atk = c.getInt(18),
            defense = c.getInt(19),
            spa = c.getInt(20),
            spd = c.getInt(21),
            spe = c.getInt(22),
            ability1 = ab1,
            ability2 = ab2,
            hiddenAbility = abh,
            spritePath = c.getString(26) ?: "",
            shinyPath = c.getString(27) ?: "",
            heightDm = c.getInt(28),
            weightHg = c.getInt(29),
            genderRate = c.getInt(30),
            captureRate = c.getInt(31),
            baseHappiness = c.getInt(32),
            growthRate = KuroI18n.localizeGrowthRate(c.getString(33) ?: "", lang),
            eggGroups = KuroI18n.localizeEggGroups(c.getString(34) ?: "", lang),
            caught = c.getInt(35) != 0,
            shinyCaught = c.getInt(36) != 0,
            nickname = c.getString(37) ?: "",
            notes = c.getString(38) ?: "",
            caughtLevel = if (c.isNull(39) || c.getInt(39) <= 0) 50 else c.getInt(39),
            caughtAbilityId = if (c.isNull(40)) null else c.getInt(40),
            caughtNatureId = if (c.isNull(41)) null else c.getInt(41),
            caughtItem = c.getString(42) ?: "",
            caughtMoveIds = moveIds,
        )
    }

    private val pokemonSelectColumns: String
        get() = """
            pf.id AS form_id,
            pf.species_id,
            pf.identifier,
            ps.name,
            ps.name_en,
            ps.genus,
            ps.flavor_text,
            pf.form_name,
            pf.showdown_name,
            pf.is_default,
            pf.is_mega,
            pf.is_regional,
            ps.is_legendary,
            ps.is_mythical,
            ps.is_paradox,
            pgd.type1_id,
            pgd.type2_id,
            pgd.hp, pgd.atk, pgd.def, pgd.spa, pgd.spd, pgd.spe,
            pgd.ability1_id, pgd.ability2_id, pgd.hidden_ability_id,
            pgd.sprite_path, pgd.shiny_path,
            pf.height_dm, pf.weight_hg,
            ps.gender_rate, ps.capture_rate, ps.base_happiness,
            ps.growth_rate, ps.egg_groups,
            COALESCE(ut.caught, 0) AS caught,
            COALESCE(ut.shiny_caught, 0) AS shiny_caught,
            COALESCE(ut.nickname, '') AS nickname,
            COALESCE(ut.notes, '') AS notes,
            COALESCE(ut.level, 50) AS caught_level,
            ut.ability_id AS caught_ability_id,
            ut.nature_id AS caught_nature_id,
            COALESCE(ut.item, '') AS caught_item,
            COALESCE(ut.move_ids_json, '[]') AS move_ids_json${if (hasSpeciesI18nCols) ", ps.genus_en, ps.genus_pt_br, ps.flavor_text_en, ps.flavor_text_pt_br" else ""}
        """.trimIndent()

    override fun listPokemon(
        gameId: Int,
        regionalOnly: Boolean,
        includeAltForms: Boolean,
        formFilter: String,
        search: String,
        typeId: Int?,
        type2Id: Int?,
        rarity: String,
        caughtFilter: String,
        profileId: Int?,
    ): List<PokemonForm> {
        val game = getGame(gameId)
        val useRegional = regionalOnly && !game.isGlobalCatalog
        val trackerGameId = if (game.isGlobalCatalog) LATEST_MAINLINE_GAME_ID else gameId
        val args = mutableListOf<String>()

        val sb = StringBuilder()
        sb.append("SELECT ").append(pokemonSelectColumns)
        sb.append(" FROM pokemon_forms pf")
        sb.append(" INNER JOIN pokemon_species ps ON ps.id = pf.species_id")
        sb.append(" INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?")
        args.add(game.generationId.toString())

        if (useRegional) {
            sb.append(" INNER JOIN regional_dex_entries rde ON rde.species_id = ps.id AND rde.game_id = ?")
            args.add(gameId.toString())
        }

        if (profileId != null) {
            sb.append(" LEFT JOIN profile_tracker ut ON ut.profile_id = ? AND ut.form_id = pf.id")
            args.add(profileId.toString())
        } else {
            sb.append(" LEFT JOIN user_tracker ut ON ut.game_id = ? AND ut.form_id = pf.id")
            args.add(trackerGameId.toString())
        }

        sb.append(" WHERE ps.id <= ? AND ps.debut_generation_id <= ? AND pf.debut_generation_id <= ?")
        args.add(game.maxSpeciesId.toString())
        args.add(game.generationId.toString())
        args.add(game.generationId.toString())

        val effectiveFormFilter = if (includeAltForms && formFilter == "default") "all" else formFilter
        when (effectiveFormFilter) {
            "default" -> sb.append(" AND pf.is_default = 1")
            "regional" -> sb.append(" AND pf.is_regional = 1")
            "mega" -> {
                sb.append(" AND pf.is_mega = 1")
                if (!game.isGlobalCatalog && !game.hasMegas) {
                    sb.append(" AND 1 = 0")
                }
            }
            "gmax" -> {
                sb.append(" AND (pf.identifier LIKE '%-gmax%' OR pf.identifier LIKE '%-eternamax%')")
                if (!game.isGlobalCatalog && game.generationId != 8) {
                    sb.append(" AND 1 = 0")
                }
            }
            "special" -> {
                sb.append(
                    " AND pf.is_default = 0 AND pf.is_mega = 0 AND pf.is_regional = 0" +
                        " AND pf.identifier NOT LIKE '%-gmax%' AND pf.identifier NOT LIKE '%-eternamax%'"
                )
            }
            else -> {
                if (!game.isGlobalCatalog) {
                    if (!game.hasMegas) {
                        sb.append(" AND pf.is_mega = 0")
                    }
                    if (game.generationId != 8) {
                        sb.append(" AND pf.identifier NOT LIKE '%-gmax%' AND pf.identifier NOT LIKE '%-eternamax%'")
                    }
                }
            }
        }

        if (typeId != null) {
            sb.append(" AND (pgd.type1_id = ? OR pgd.type2_id = ?)")
            args.add(typeId.toString())
            args.add(typeId.toString())
        }
        if (type2Id != null) {
            sb.append(" AND (pgd.type1_id = ? OR pgd.type2_id = ?)")
            args.add(type2Id.toString())
            args.add(type2Id.toString())
        }

        when (rarity) {
            "common" -> sb.append(" AND ps.is_legendary = 0 AND ps.is_mythical = 0 AND ps.is_paradox = 0")
            "legendary" -> sb.append(" AND ps.is_legendary = 1")
            "mythical" -> sb.append(" AND ps.is_mythical = 1")
            "paradox" -> sb.append(" AND ps.is_paradox = 1")
        }

        when (caughtFilter) {
            "caught" -> sb.append(" AND COALESCE(ut.caught, 0) = 1")
            "missing" -> sb.append(" AND COALESCE(ut.caught, 0) = 0")
            "shiny" -> sb.append(" AND COALESCE(ut.shiny_caught, 0) = 1")
        }

        sb.append(
            if (useRegional) " ORDER BY rde.entry_order, pf.is_default DESC, pf.id"
            else " ORDER BY ps.id, pf.is_default DESC, pf.id"
        )

        val results = mutableListOf<PokemonForm>()
        db.rawQuery(sb.toString(), args.toTypedArray()).use { c ->
            while (c.moveToNext()) {
                results.add(cursorToPokemonForm(c, game.hasAbilities))
            }
        }

        val normQuery = normalizeSearch(search)
        if (normQuery.isEmpty()) return results

        return results.filter { mon ->
            val haystack = normalizeSearch(
                listOfNotNull(
                    mon.speciesId.toString(),
                    mon.dexNumberStr,
                    mon.name,
                    mon.nameEn,
                    mon.formName,
                    mon.type1.name,
                    mon.type1.nameEn,
                    mon.type2?.name,
                    mon.type2?.nameEn,
                    mon.ability1?.name,
                    mon.ability2?.name,
                    mon.hiddenAbility?.name,
                    mon.nickname,
                ).joinToString(" ")
            )
            normQuery in haystack
        }
    }

    override fun getPokemonForm(formId: Int, gameId: Int, profileId: Int?): PokemonForm? {
        val game = getGame(gameId)
        val trackerGameId = if (game.isGlobalCatalog) LATEST_MAINLINE_GAME_ID else gameId
        val trackerJoin = if (profileId != null) {
            "LEFT JOIN profile_tracker ut ON ut.profile_id = ? AND ut.form_id = pf.id"
        } else {
            "LEFT JOIN user_tracker ut ON ut.game_id = ? AND ut.form_id = pf.id"
        }
        val sql = """
            SELECT $pokemonSelectColumns
            FROM pokemon_forms pf
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?
            $trackerJoin
            WHERE pf.id = ?
        """.trimIndent()
        val args = arrayOf(
            game.generationId.toString(),
            (profileId ?: trackerGameId).toString(),
            formId.toString(),
        )
        return db.rawQuery(sql, args).use { c ->
            if (c.moveToFirst()) cursorToPokemonForm(c, game.hasAbilities) else null
        }
    }

    override fun getFormsForSpecies(
        speciesId: Int,
        gameId: Int,
        profileId: Int?,
        includeAllForms: Boolean,
    ): List<PokemonForm> {
        val game = getGame(gameId)
        val showAll = includeAllForms || game.isGlobalCatalog
        val effectiveGenId = if (showAll) 9 else game.generationId
        val trackerGameId = if (game.isGlobalCatalog) LATEST_MAINLINE_GAME_ID else gameId
        val trackerJoin = if (profileId != null) {
            "LEFT JOIN profile_tracker ut ON ut.profile_id = ? AND ut.form_id = pf.id"
        } else {
            "LEFT JOIN user_tracker ut ON ut.game_id = ? AND ut.form_id = pf.id"
        }
        val extraFilters = buildString {
            if (!showAll) {
                if (!game.hasMegas) append(" AND pf.is_mega = 0")
                if (game.generationId != 8) {
                    append(" AND pf.identifier NOT LIKE '%-gmax%' AND pf.identifier NOT LIKE '%-eternamax%'")
                }
            }
        }
        val sql = """
            SELECT $pokemonSelectColumns
            FROM pokemon_forms pf
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?
            $trackerJoin
            WHERE pf.species_id = ?
              AND pf.debut_generation_id <= ?
              $extraFilters
            ORDER BY pf.is_default DESC, pf.is_regional DESC, pf.is_mega DESC, pf.id
        """.trimIndent()
        val args = arrayOf(
            effectiveGenId.toString(),
            (profileId ?: trackerGameId).toString(),
            speciesId.toString(),
            effectiveGenId.toString(),
        )
        val list = mutableListOf<PokemonForm>()
        db.rawQuery(sql, args).use { c ->
            while (c.moveToNext()) list.add(cursorToPokemonForm(c, if (showAll) true else game.hasAbilities))
        }
        return list
    }

    private data class SpecialFormInfo(
        val formId: Int,
        val speciesId: Int,
        val identifier: String,
        val formName: String,
        val spritePath: String,
        val shinyPath: String,
    )

    private data class RegionalStageInfo(
        val formId: Int,
        val speciesId: Int,
        val formName: String,
        val spritePath: String,
        val shinyPath: String,
    )

    private data class RawEvolutionRow(
        val speciesId: Int,
        val defaultFormId: Int,
        val name: String,
        val evolvesFromSpeciesId: Int?,
        val evolutionDetail: String,
        val debutGen: Int,
        val spritePath: String,
        val shinyPath: String,
    )

    override fun getEvolutionChain(speciesId: Int, gameId: Int, formId: Int?): List<EvolutionStage> {
        val game = getGame(gameId)
        val chainId = db.rawQuery(
            "SELECT evolution_chain_id FROM pokemon_species WHERE id = ?",
            arrayOf(speciesId.toString()),
        ).use { c ->
            if (c.moveToFirst() && !c.isNull(0)) c.getInt(0) else null
        } ?: return emptyList()

        var activeRegion: String? = null
        var activeSpecialForm: SpecialFormInfo? = null

        if (formId != null) {
            val formGen = if (game.isGlobalCatalog) 9 else game.generationId
            db.rawQuery(
                """
                SELECT pf.id, pf.species_id, pf.identifier, pf.form_name, pf.is_default,
                       pf.is_mega, pf.is_regional, pf.regional_region,
                       COALESCE(pgd.sprite_path, '') AS sprite_path,
                       COALESCE(pgd.shiny_path, '') AS shiny_path
                FROM pokemon_forms pf
                LEFT JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?
                WHERE pf.id = ?
                """.trimIndent(),
                arrayOf(formGen.toString(), formId.toString()),
            ).use { c ->
                if (c.moveToFirst()) {
                    val fId = c.getInt(0)
                    val fSp = c.getInt(1)
                    val ident = c.getString(2) ?: ""
                    val fName = c.getString(3) ?: ""
                    val isMega = c.getInt(5) != 0
                    val isReg = c.getInt(6) != 0
                    val regRegion = if (c.isNull(7)) "" else (c.getString(7) ?: "")
                    val spPath = c.getString(8) ?: ""
                    val shPath = c.getString(9) ?: ""
                    when {
                        isReg && regRegion.isNotBlank() -> activeRegion = regRegion
                        "white-striped" in ident -> activeRegion = "white-striped"
                        isMega || "-gmax" in ident || "-eternamax" in ident -> {
                            activeSpecialForm = SpecialFormInfo(fId, fSp, ident, fName, spPath, shPath)
                        }
                    }
                }
            }
        }

        if (activeRegion == null && speciesId in REGIONAL_ONLY_EVOLUTIONS) {
            activeRegion = REGIONAL_ONLY_EVOLUTIONS[speciesId]
        }

        val genForSprites = if (activeRegion != null || activeSpecialForm != null || game.isGlobalCatalog) {
            9
        } else {
            game.generationId
        }

        val rawRows = mutableListOf<RawEvolutionRow>()
        db.rawQuery(
            """
            SELECT
                ps.id AS species_id,
                pf.id AS default_form_id,
                ps.name,
                ps.evolves_from_species_id,
                ps.evolution_detail,
                ps.debut_generation_id,
                COALESCE(pgd.sprite_path, '') AS sprite_path,
                COALESCE(pgd.shiny_path, '') AS shiny_path
            FROM pokemon_species ps
            INNER JOIN pokemon_forms pf ON pf.species_id = ps.id AND pf.is_default = 1
            LEFT JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?
            WHERE ps.evolution_chain_id = ?
              AND ps.debut_generation_id <= ?
              AND ps.id <= ?
            ORDER BY ps.evolves_from_species_id IS NOT NULL, ps.evolves_from_species_id, ps.id
            """.trimIndent(),
            arrayOf(
                genForSprites.toString(),
                chainId.toString(),
                game.generationId.toString(),
                game.maxSpeciesId.toString(),
            ),
        ).use { c ->
            while (c.moveToNext()) {
                rawRows.add(
                    RawEvolutionRow(
                        speciesId = c.getInt(0),
                        defaultFormId = c.getInt(1),
                        name = c.getString(2),
                        evolvesFromSpeciesId = if (c.isNull(3)) null else c.getInt(3),
                        evolutionDetail = c.getString(4) ?: "",
                        debutGen = c.getInt(5),
                        spritePath = c.getString(6) ?: "",
                        shinyPath = c.getString(7) ?: "",
                    )
                )
            }
        }

        val regionalBySpecies = HashMap<Int, RegionalStageInfo>()
        if (activeRegion != null && rawRows.isNotEmpty()) {
            val spIds = rawRows.map { it.speciesId }
            val ph = spIds.joinToString(",") { "?" }
            val regCursor = if (activeRegion == "white-striped") {
                db.rawQuery(
                    """
                    SELECT pf.id AS form_id, pf.species_id, pf.form_name,
                           COALESCE(pgd.sprite_path, '') AS sprite_path,
                           COALESCE(pgd.shiny_path, '') AS shiny_path
                    FROM pokemon_forms pf
                    LEFT JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = 9
                    WHERE pf.species_id IN ($ph) AND pf.identifier LIKE '%white-striped%'
                    """.trimIndent(),
                    spIds.map { it.toString() }.toTypedArray(),
                )
            } else {
                db.rawQuery(
                    """
                    SELECT pf.id AS form_id, pf.species_id, pf.form_name,
                           COALESCE(pgd.sprite_path, '') AS sprite_path,
                           COALESCE(pgd.shiny_path, '') AS shiny_path
                    FROM pokemon_forms pf
                    LEFT JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = 9
                    WHERE pf.species_id IN ($ph) AND pf.regional_region = ?
                    ORDER BY pf.id
                    """.trimIndent(),
                    (spIds.map { it.toString() } + activeRegion!!).toTypedArray(),
                )
            }
            regCursor.use { c ->
                while (c.moveToNext()) {
                    val spId = c.getInt(1)
                    if (spId !in regionalBySpecies) {
                        regionalBySpecies[spId] = RegionalStageInfo(
                            formId = c.getInt(0),
                            speciesId = spId,
                            formName = c.getString(2) ?: "",
                            spritePath = c.getString(3) ?: "",
                            shinyPath = c.getString(4) ?: "",
                        )
                    }
                }
            }
        }

        val hiddenBaseSet = BASE_EVOS_HIDDEN_FOR_REGION[activeRegion.orEmpty()].orEmpty()
        val filteredRows = rawRows.filter { r ->
            val reqReg = REGIONAL_ONLY_EVOLUTIONS[r.speciesId]
            if (reqReg != null && activeRegion != reqReg) return@filter false
            if (activeRegion != null && r.speciesId in hiddenBaseSet) return@filter false
            true
        }

        val presentIds = filteredRows.map { it.speciesId }.toSet()
        val byParent = LinkedHashMap<Int?, MutableList<RawEvolutionRow>>()
        for (row in filteredRows) {
            val parent = if (row.evolvesFromSpeciesId in presentIds) row.evolvesFromSpeciesId else null
            byParent.getOrPut(parent) { mutableListOf() }.add(row)
        }

        val regionShort = mapOf(
            "alola" to "Alola",
            "galar" to "Galar",
            "hisui" to "Hisui",
            "paldea" to "Paldea",
            "white-striped" to "Raya Blanca",
        )

        val ordered = mutableListOf<EvolutionStage>()
        val queue = ArrayDeque<RawEvolutionRow>(byParent[null].orEmpty())
        val visited = mutableSetOf<Int>()
        val lang = activeLang
        while (queue.isNotEmpty()) {
            val cur = queue.removeFirst()
            if (!visited.add(cur.speciesId)) continue
            val regMatch = regionalBySpecies[cur.speciesId]
            val stage = if (regMatch != null && activeRegion != null) {
                val rLabel = regionShort[activeRegion] ?: activeRegion.replaceFirstChar { it.uppercase() }
                val rawDet = REGIONAL_EVO_DETAIL_OVERRIDES[activeRegion to cur.speciesId] ?: cur.evolutionDetail
                EvolutionStage(
                    speciesId = cur.speciesId,
                    defaultFormId = regMatch.formId,
                    name = "${cur.name} ($rLabel)",
                    evolvesFromSpeciesId = cur.evolvesFromSpeciesId,
                    evolutionDetail = localizeEvoDetail(rawDet, lang),
                    spritePath = regMatch.spritePath.ifBlank { cur.spritePath },
                    shinyPath = regMatch.shinyPath.ifBlank { cur.shinyPath },
                    isAvailableInGen = cur.debutGen <= game.generationId,
                )
            } else {
                val rawDet = if (activeRegion == null) {
                    BASE_EVO_DETAIL_OVERRIDES[cur.speciesId] ?: cur.evolutionDetail
                } else {
                    cur.evolutionDetail
                }
                EvolutionStage(
                    speciesId = cur.speciesId,
                    defaultFormId = cur.defaultFormId,
                    name = cur.name,
                    evolvesFromSpeciesId = cur.evolvesFromSpeciesId,
                    evolutionDetail = localizeEvoDetail(rawDet, lang),
                    spritePath = cur.spritePath,
                    shinyPath = cur.shinyPath,
                    isAvailableInGen = cur.debutGen <= game.generationId,
                )
            }
            ordered.add(stage)
            byParent[cur.speciesId]?.forEach { queue.addLast(it) }
        }

        activeSpecialForm?.let { sf ->
            val cond = when {
                "-primal" in sf.identifier -> "Regresión Primigenia"
                "-gmax" in sf.identifier || "-eternamax" in sf.identifier -> "Factor Gigamax"
                else -> "Megaevolución"
            }
            ordered.add(
                EvolutionStage(
                    speciesId = sf.speciesId,
                    defaultFormId = sf.formId,
                    name = KuroI18n.localizeFormName(sf.formName, lang),
                    evolvesFromSpeciesId = sf.speciesId,
                    evolutionDetail = localizeEvoDetail(cond, lang),
                    spritePath = sf.spritePath,
                    shinyPath = sf.shinyPath,
                    isAvailableInGen = true,
                )
            )
        }

        return ordered
    }

    override fun getLearnset(
        formId: Int,
        gameId: Int,
        method: String?,
        fallbackToBaseForm: Boolean,
        fallbackToLatestGen: Boolean,
    ): List<LearnsetEntry> {
        val game = getGame(gameId)
        var entries = queryLearnsetEntries(formId, gameId, game, method)
        if (entries.isEmpty() && fallbackToBaseForm) {
            val baseFormId = db.rawQuery(
                """
                SELECT pf2.id
                FROM pokemon_forms pf1
                INNER JOIN pokemon_forms pf2 ON pf2.species_id = pf1.species_id AND pf2.is_default = 1
                WHERE pf1.id = ? AND pf1.is_default = 0
                """.trimIndent(),
                arrayOf(formId.toString()),
            ).use { c -> if (c.moveToFirst()) c.getInt(0) else null }
            if (baseFormId != null) {
                entries = queryLearnsetEntries(baseFormId, gameId, game, method)
            }
        }
        if (entries.isEmpty() && fallbackToLatestGen) {
            val speciesId = db.rawQuery(
                "SELECT species_id FROM pokemon_forms WHERE id = ?",
                arrayOf(formId.toString()),
            ).use { c -> if (c.moveToFirst()) c.getInt(0) else null }
            if (speciesId != null) {
                val latestCtx = getLatestGameWithLearnset(formId, speciesId)
                if (latestCtx != null && latestCtx.id != gameId) {
                    entries = queryLearnsetEntries(formId, latestCtx.id, latestCtx, method)
                }
            }
        }
        return entries
    }

    private fun queryLearnsetEntries(
        formId: Int,
        gameId: Int,
        game: GameContext,
        method: String?,
    ): List<LearnsetEntry> {
        val isGenMode = gameId in GENERATION_CANONICAL_GAME_IDS.values
        val args = mutableListOf<String>()
        val extraCols = buildString {
            if (hasMoveI18nCols) append(", m.name_pt_br, m.description_en, m.description_pt_br")
            if (hasMoveGenEffectChanceCol) append(", mgd.effect_chance")
            if (hasMoveEffectCols) append(", m.effect_es, m.effect_en, m.effect_pt_br")
        }
        val sql: String

        if (isGenMode) {
            val vgIds = mutableListOf<Int>()
            db.rawQuery(
                "SELECT version_group_id FROM games WHERE generation_id = ?",
                arrayOf(game.generationId.toString()),
            ).use { c ->
                while (c.moveToNext()) vgIds.add(c.getInt(0))
            }
            if (vgIds.isEmpty()) vgIds.add(game.versionGroupId)
            val vgList = vgIds.joinToString(",")
            val methodClause = if (method != null) " AND l.method = ?" else ""
            args.add(game.generationId.toString())
            args.add(formId.toString())
            if (method != null) args.add(method)
            sql = """
                SELECT
                    m.id, m.identifier, m.name, m.name_en, m.description,
                    mgd.type_id, mgd.category, mgd.power, mgd.accuracy, mgd.pp, mgd.priority,
                    l.method, MIN(l.level) AS level$extraCols
                FROM learnsets l
                INNER JOIN moves m ON m.id = l.move_id
                INNER JOIN move_gen_data mgd ON mgd.move_id = m.id AND mgd.generation_id = ?
                WHERE l.form_id = ?
                  AND l.version_group_id IN ($vgList)
                  $methodClause
                GROUP BY m.id, l.method
                ORDER BY
                    CASE l.method
                        WHEN 'level-up' THEN 0
                        WHEN 'machine' THEN 1
                        WHEN 'tutor' THEN 2
                        WHEN 'egg' THEN 3
                        ELSE 4
                    END,
                    MIN(l.level),
                    m.name
            """.trimIndent()
        } else {
            val methodClause = if (method != null) " AND l.method = ?" else ""
            args.add(game.generationId.toString())
            args.add(formId.toString())
            args.add(game.versionGroupId.toString())
            if (method != null) args.add(method)
            sql = """
                SELECT
                    m.id, m.identifier, m.name, m.name_en, m.description,
                    mgd.type_id, mgd.category, mgd.power, mgd.accuracy, mgd.pp, mgd.priority,
                    l.method, l.level$extraCols
                FROM learnsets l
                INNER JOIN moves m ON m.id = l.move_id
                INNER JOIN move_gen_data mgd ON mgd.move_id = m.id AND mgd.generation_id = ?
                WHERE l.form_id = ?
                  AND l.version_group_id = ?
                  $methodClause
                ORDER BY
                    CASE l.method
                        WHEN 'level-up' THEN 0
                        WHEN 'machine' THEN 1
                        WHEN 'tutor' THEN 2
                        WHEN 'egg' THEN 3
                        ELSE 4
                    END,
                    l.level,
                    m.name
            """.trimIndent()
        }

        val entries = mutableListOf<LearnsetEntry>()
        val lang = activeLang
        db.rawQuery(sql, args.toTypedArray()).use { c ->
            while (c.moveToNext()) {
                val typeInfo = typesCache[c.getInt(5)] ?: typesCache.values.first()
                val nameEs = c.getString(2)
                val nameEn = c.getString(3)
                val descEs = c.getString(4) ?: ""
                var col = 13
                val namePt = if (hasMoveI18nCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val descEn = if (hasMoveI18nCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val descPt = if (hasMoveI18nCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effectChance = if (hasMoveGenEffectChanceCol) { val v = if (!c.isNull(col)) c.getInt(col) else null; col++; v } else null
                val effEs = if (hasMoveEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effEn = if (hasMoveEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effPt = if (hasMoveEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; v } else null
                val (mvName, mvDesc) = resolveMoveLocalized(nameEs, nameEn, descEs, namePt, descEn, descPt, lang)
                val mvEffect = resolveEffectLocalized(effEs, effEn, effPt, lang)
                entries.add(
                    LearnsetEntry(
                        move = MoveInfo(
                            id = c.getInt(0),
                            identifier = c.getString(1),
                            name = mvName,
                            nameEn = nameEn,
                            description = mvDesc,
                            typeInfo = typeInfo,
                            category = c.getString(6),
                            power = if (c.isNull(7)) null else c.getInt(7),
                            accuracy = if (c.isNull(8)) null else c.getInt(8),
                            pp = if (c.isNull(9)) null else c.getInt(9),
                            priority = c.getInt(10),
                            effectChance = effectChance,
                            effectText = mvEffect,
                        ),
                        method = c.getString(11),
                        level = c.getInt(12),
                    )
                )
            }
        }
        return entries
    }

    override fun getEncounters(formId: Int, gameId: Int): List<EncounterEntry> {
        val game = getGame(gameId)
        val entries = mutableListOf<EncounterEntry>()
        val isGenMode = gameId in GENERATION_CANONICAL_GAME_IDS.values
        val cursor = if (isGenMode) {
            db.rawQuery(
                """
                SELECT e.location_name, e.method, MIN(e.min_level), MAX(e.max_level), MAX(e.chance)
                FROM encounters e
                INNER JOIN games g ON g.id = e.game_id
                WHERE e.form_id = ? AND g.generation_id = ?
                GROUP BY e.location_name, e.method
                ORDER BY MAX(e.chance) DESC, e.location_name
                """.trimIndent(),
                arrayOf(formId.toString(), game.generationId.toString()),
            )
        } else {
            db.rawQuery(
                """
                SELECT location_name, method, min_level, max_level, chance
                FROM encounters
                WHERE form_id = ? AND game_id = ?
                ORDER BY chance DESC, location_name
                """.trimIndent(),
                arrayOf(formId.toString(), gameId.toString()),
            )
        }
        val lang = activeLang
        cursor.use { c ->
            while (c.moveToNext()) {
                entries.add(
                    EncounterEntry(
                        locationName = c.getString(0),
                        method = localizeEncounterMethod(c.getString(1), lang),
                        minLevel = c.getInt(2),
                        maxLevel = c.getInt(3),
                        chance = c.getInt(4),
                    )
                )
            }
        }
        return entries
    }

    override fun listMoves(
        generationId: Int,
        search: String,
        typeId: Int?,
        category: String,
    ): List<MoveInfo> {
        val args = mutableListOf(generationId.toString(), generationId.toString())
        val extraCols = buildString {
            if (hasMoveI18nCols) append(", m.name_pt_br, m.description_en, m.description_pt_br")
            if (hasMoveGenEffectChanceCol) append(", mgd.effect_chance")
            if (hasMoveEffectCols) append(", m.effect_es, m.effect_en, m.effect_pt_br")
        }
        val sb = StringBuilder(
            """
            SELECT
                m.id, m.identifier, m.name, m.name_en, m.description,
                mgd.type_id, mgd.category, mgd.power, mgd.accuracy, mgd.pp, mgd.priority$extraCols
            FROM moves m
            INNER JOIN move_gen_data mgd ON mgd.move_id = m.id AND mgd.generation_id = ?
            WHERE m.debut_generation_id <= ?
            """.trimIndent()
        )
        if (typeId != null) {
            sb.append(" AND mgd.type_id = ?")
            args.add(typeId.toString())
        }
        if (category in setOf("physical", "special", "status")) {
            sb.append(" AND mgd.category = ?")
            args.add(category)
        }
        sb.append(" ORDER BY m.name")

        val moves = mutableListOf<MoveInfo>()
        val lang = activeLang
        db.rawQuery(sb.toString(), args.toTypedArray()).use { c ->
            while (c.moveToNext()) {
                val typeInfo = typesCache[c.getInt(5)] ?: typesCache.values.first()
                val nameEs = c.getString(2)
                val nameEn = c.getString(3)
                val descEs = c.getString(4) ?: ""
                var col = 11
                val namePt = if (hasMoveI18nCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val descEn = if (hasMoveI18nCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val descPt = if (hasMoveI18nCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effectChance = if (hasMoveGenEffectChanceCol) { val v = if (!c.isNull(col)) c.getInt(col) else null; col++; v } else null
                val effEs = if (hasMoveEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effEn = if (hasMoveEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effPt = if (hasMoveEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; v } else null
                val (mvName, mvDesc) = resolveMoveLocalized(nameEs, nameEn, descEs, namePt, descEn, descPt, lang)
                val mvEffect = resolveEffectLocalized(effEs, effEn, effPt, lang)
                moves.add(
                    MoveInfo(
                        id = c.getInt(0),
                        identifier = c.getString(1),
                        name = mvName,
                        nameEn = nameEn,
                        description = mvDesc,
                        typeInfo = typeInfo,
                        category = c.getString(6),
                        power = if (c.isNull(7)) null else c.getInt(7),
                        accuracy = if (c.isNull(8)) null else c.getInt(8),
                        pp = if (c.isNull(9)) null else c.getInt(9),
                        priority = c.getInt(10),
                        effectChance = effectChance,
                        effectText = mvEffect,
                    )
                )
            }
        }
        if (lang != "es") {
            moves.sortBy { normalizeSearch(it.name) }
        }
        val norm = normalizeSearch(search)
        if (norm.isEmpty()) return moves
        return moves.filter { mv ->
            norm in normalizeSearch("${mv.name} ${mv.nameEn} ${mv.effectText} ${mv.description} ${mv.typeInfo.name}")
        }
    }

    override fun listAbilities(generationId: Int, search: String): List<AbilityInfo> {
        val abilities = mutableListOf<AbilityInfo>()
        val lang = activeLang
        val abCols = buildList {
            add("id"); add("identifier"); add("name"); add("name_en"); add("description")
            if (hasAbilityDescEnCol) add("description_en")
            if (hasAbilityPtBrCols) { add("name_pt_br"); add("description_pt_br") }
            if (hasAbilityEffectCols) { add("effect_es"); add("effect_en"); add("effect_pt_br") }
        }.joinToString(", ")
        db.rawQuery(
            "SELECT $abCols FROM abilities WHERE debut_generation_id <= ? ORDER BY name",
            arrayOf(generationId.toString()),
        ).use { c ->
            while (c.moveToNext()) {
                val nameEs = c.getString(2)
                val nameEn = c.getString(3)
                val descEs = c.getString(4) ?: ""
                var col = 5
                val descEn = if (hasAbilityDescEnCol) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val namePt = if (hasAbilityPtBrCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val descPt = if (hasAbilityPtBrCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effEs = if (hasAbilityEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effEn = if (hasAbilityEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; col++; v } else null
                val effPt = if (hasAbilityEffectCols) { val v = if (!c.isNull(col)) c.getString(col) else null; v } else null
                val (abName, abDesc) = resolveAbilityLocalized(nameEs, nameEn, descEs, descEn, namePt, descPt, lang)
                val abEffect = resolveEffectLocalized(effEs, effEn, effPt, lang)
                abilities.add(
                    AbilityInfo(
                        id = c.getInt(0),
                        identifier = c.getString(1),
                        name = abName,
                        nameEn = nameEn,
                        description = abDesc,
                        effectText = abEffect,
                    )
                )
            }
        }
        if (lang != "es") {
            abilities.sortBy { normalizeSearch(it.name) }
        }
        val norm = normalizeSearch(search)
        if (norm.isEmpty()) return abilities
        return abilities.filter { ab ->
            norm in normalizeSearch("${ab.name} ${ab.nameEn} ${ab.effectText} ${ab.description}")
        }
    }

    override fun listItems(
        generationId: Int,
        search: String,
        categoryKey: String,
    ): List<ItemInfo> {
        if (!hasItemsTable) return emptyList()
        val args = mutableListOf(generationId.toString())
        val sb = StringBuilder(
            """
            SELECT
                id, identifier, category_key,
                name, name_en, name_pt_br,
                effect_es, effect_en, effect_pt_br,
                description, description_en, description_pt_br,
                fling_power, cost, debut_generation_id
            FROM items
            WHERE debut_generation_id <= ?
            """.trimIndent()
        )
        if (categoryKey != "all" && categoryKey.isNotBlank()) {
            sb.append(" AND category_key = ?")
            args.add(categoryKey)
        }
        sb.append(" ORDER BY name")

        val items = mutableListOf<ItemInfo>()
        val lang = activeLang
        db.rawQuery(sb.toString(), args.toTypedArray()).use { c ->
            while (c.moveToNext()) {
                val nameEs = c.getString(3)
                val nameEn = c.getString(4)
                val namePt = c.getString(5)
                val effEs = c.getString(6)
                val effEn = c.getString(7)
                val effPt = c.getString(8)
                val descEs = c.getString(9) ?: ""
                val descEn = c.getString(10)
                val descPt = c.getString(11)

                val itemName = when (lang) {
                    "en" -> nameEn.ifBlank { nameEs }
                    "pt_BR" -> namePt?.takeIf { it.isNotBlank() } ?: nameEn.ifBlank { nameEs }
                    else -> nameEs.ifBlank { nameEn }
                }
                val itemEffect = resolveEffectLocalized(effEs, effEn, effPt, lang)
                val itemDesc = when (lang) {
                    "en" -> descEn?.takeIf { it.isNotBlank() } ?: descEs
                    "pt_BR" -> descPt?.takeIf { it.isNotBlank() }
                        ?: descEn?.takeIf { it.isNotBlank() }
                        ?: descEs
                    else -> descEs.ifBlank { descEn ?: "" }
                }

                items.add(
                    ItemInfo(
                        id = c.getInt(0),
                        identifier = c.getString(1),
                        name = itemName,
                        nameEn = nameEn,
                        categoryKey = c.getString(2),
                        effectText = itemEffect,
                        description = itemDesc,
                        flingPower = if (c.isNull(12)) null else c.getInt(12),
                        cost = c.getInt(13),
                        debutGenerationId = c.getInt(14),
                    )
                )
            }
        }
        items.sortBy { normalizeSearch(it.name) }
        val norm = normalizeSearch(search)
        if (norm.isEmpty()) return items
        return items.filter { it ->
            norm in normalizeSearch("${it.name} ${it.nameEn} ${it.effectText} ${it.description}")
        }
    }

    override fun getTopSpeedThreats(gameId: Int, limit: Int): List<PokemonForm> {
        val game = getGame(gameId)
        val formIds = mutableListOf<Int>()
        db.rawQuery(
            """
            SELECT pf.id
            FROM pokemon_forms pf
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?
            WHERE pf.is_default = 1
              AND ps.id <= ?
              AND ps.debut_generation_id <= ?
              AND (pgd.hp + pgd.atk + pgd.def + pgd.spa + pgd.spd + pgd.spe) >= 480
            ORDER BY pgd.spe DESC, (pgd.hp + pgd.atk + pgd.def + pgd.spa + pgd.spd + pgd.spe) DESC
            LIMIT ?
            """.trimIndent(),
            arrayOf(
                game.generationId.toString(),
                game.maxSpeciesId.toString(),
                game.generationId.toString(),
                limit.toString(),
            ),
        ).use { c ->
            while (c.moveToNext()) formIds.add(c.getInt(0))
        }
        return formIds.mapNotNull { getPokemonForm(it, gameId) }
    }

    override fun findPokemonByShowdownName(rawName: String, gameId: Int): PokemonForm? {
        val game = getGame(gameId)
        val target = normalizeSearch(rawName)
        var foundFormId: Int? = null
        db.rawQuery(
            """
            SELECT pf.id, pf.showdown_name, pf.identifier, ps.name, ps.name_en
            FROM pokemon_forms pf
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?
            WHERE ps.id <= ? AND pf.debut_generation_id <= ?
            """.trimIndent(),
            arrayOf(
                game.generationId.toString(),
                game.maxSpeciesId.toString(),
                game.generationId.toString(),
            ),
        ).use { c ->
            while (c.moveToNext()) {
                val candidates = listOf(c.getString(1), c.getString(2), c.getString(3), c.getString(4))
                if (candidates.any { normalizeSearch(it) == target }) {
                    foundFormId = c.getInt(0)
                    break
                }
            }
        }
        return foundFormId?.let { getPokemonForm(it, gameId) }
    }

    override fun findMoveByName(rawName: String, generationId: Int): MoveInfo? {
        val target = normalizeSearch(rawName)
        return listMoves(generationId).firstOrNull { mv ->
            target == normalizeSearch(mv.nameEn) ||
                target == normalizeSearch(mv.name) ||
                target == normalizeSearch(mv.identifier)
        }
    }

    override fun findAbilityByName(rawName: String, generationId: Int): AbilityInfo? {
        val target = normalizeSearch(rawName)
        return listAbilities(generationId).firstOrNull { ab ->
            target == normalizeSearch(ab.nameEn) ||
                target == normalizeSearch(ab.name) ||
                target == normalizeSearch(ab.identifier)
        }
    }

    override fun findNatureByName(rawName: String): NatureInfo? {
        val target = normalizeSearch(rawName)
        return listNatures().firstOrNull { nat ->
            target == normalizeSearch(nat.nameEn) ||
                target == normalizeSearch(nat.name) ||
                target == normalizeSearch(nat.identifier)
        }
    }

    // ------------------------------------------------------------------
    // Custom Playthrough / ROM Hack Tracker Profiles
    // ------------------------------------------------------------------

    override fun listTrackerProfiles(): List<TrackerProfile> {
        val list = mutableListOf<TrackerProfile>()
        db.rawQuery(
            "SELECT profile_id, name, base_game_id, notes, updated_at FROM tracker_profiles ORDER BY profile_id ASC",
            null,
        ).use { c ->
            while (c.moveToNext()) {
                list.add(
                    TrackerProfile(
                        profileId = c.getInt(0),
                        name = c.getString(1),
                        baseGameId = c.getInt(2),
                        notes = c.getString(3) ?: "",
                        updatedAt = c.getString(4) ?: "",
                    )
                )
            }
        }
        return list
    }

    override fun getTrackerProfile(profileId: Int): TrackerProfile {
        db.rawQuery(
            "SELECT profile_id, name, base_game_id, notes, updated_at FROM tracker_profiles WHERE profile_id = ?",
            arrayOf(profileId.toString()),
        ).use { c ->
            if (c.moveToFirst()) {
                return TrackerProfile(
                    profileId = c.getInt(0),
                    name = c.getString(1),
                    baseGameId = c.getInt(2),
                    notes = c.getString(3) ?: "",
                    updatedAt = c.getString(4) ?: "",
                )
            }
        }
        return listTrackerProfiles().firstOrNull()
            ?: createTrackerProfile("Mi Partida Principal", ALL_GAMES_ID)
    }

    override fun createTrackerProfile(name: String, baseGameId: Int, notes: String): TrackerProfile =
        synchronized(lock) {
            val cleanName = name.trim().ifEmpty { "Nueva Partida" }
            val now = Instant.now().toString()
            val cv = ContentValues().apply {
                put("name", cleanName)
                put("base_game_id", baseGameId)
                put("notes", notes.trim())
                put("updated_at", now)
            }
            val id = db.insert("tracker_profiles", null, cv).toInt()
            TrackerProfile(id, cleanName, baseGameId, notes.trim(), now)
        }

    override fun updateTrackerProfile(
        profileId: Int,
        name: String?,
        baseGameId: Int?,
        notes: String?,
    ): TrackerProfile = synchronized(lock) {
        val cur = getTrackerProfile(profileId)
        val newName = name?.trim()?.ifEmpty { cur.name } ?: cur.name
        val newBase = baseGameId ?: cur.baseGameId
        val newNotes = notes?.trim() ?: cur.notes
        val now = Instant.now().toString()
        val cv = ContentValues().apply {
            put("name", newName)
            put("base_game_id", newBase)
            put("notes", newNotes)
            put("updated_at", now)
        }
        db.update("tracker_profiles", cv, "profile_id = ?", arrayOf(profileId.toString()))
        TrackerProfile(profileId, newName, newBase, newNotes, now)
    }

    override fun deleteTrackerProfile(profileId: Int) = synchronized(lock) {
        db.delete("tracker_profiles", "profile_id = ?", arrayOf(profileId.toString()))
        val remaining = db.rawQuery("SELECT COUNT(*) FROM tracker_profiles", null).use { c ->
            if (c.moveToFirst()) c.getInt(0) else 0
        }
        if (remaining == 0) {
            createTrackerProfile("Mi Partida Principal", ALL_GAMES_ID)
        }
    }

    override fun setTrackerStatus(
        gameId: Int,
        formId: Int,
        caught: Boolean?,
        shinyCaught: Boolean?,
        nickname: String?,
        notes: String?,
        level: Int?,
        abilityIdSet: Boolean,
        abilityId: Int?,
        natureIdSet: Boolean,
        natureId: Int?,
        item: String?,
        moveIds: List<Int>?,
        profileId: Int?,
    ): TrackerEntry = synchronized(lock) {
        val resolvedGameId = if (gameId == ALL_GAMES_ID) LATEST_MAINLINE_GAME_ID else gameId
        val table = if (profileId != null) "profile_tracker" else "user_tracker"
        val keyCol = if (profileId != null) "profile_id" else "game_id"
        val keyVal = (profileId ?: resolvedGameId).toString()

        var curCaught = false
        var curShiny = false
        var curNick = ""
        var curNotes = ""
        var curLevel = 50
        var curAb: Int? = null
        var curNat: Int? = null
        var curItem = ""
        var curMoves = emptyList<Int>()

        db.rawQuery(
            """
            SELECT caught, shiny_caught, nickname, notes, level, ability_id, nature_id, item, move_ids_json
            FROM $table
            WHERE $keyCol = ? AND form_id = ?
            """.trimIndent(),
            arrayOf(keyVal, formId.toString()),
        ).use { c ->
            if (c.moveToFirst()) {
                curCaught = c.getInt(0) != 0
                curShiny = c.getInt(1) != 0
                curNick = c.getString(2) ?: ""
                curNotes = c.getString(3) ?: ""
                curLevel = if (c.isNull(4) || c.getInt(4) <= 0) 50 else c.getInt(4)
                curAb = if (c.isNull(5)) null else c.getInt(5)
                curNat = if (c.isNull(6)) null else c.getInt(6)
                curItem = c.getString(7) ?: ""
                curMoves = parseIntListJson(c.getString(8))
            }
        }

        val newShiny = shinyCaught ?: curShiny
        val newCaught = if (newShiny) true else (caught ?: curCaught)
        val newNick = nickname?.trim() ?: curNick
        val newNotes = notes?.trim() ?: curNotes
        val newLevel = (level ?: curLevel).coerceIn(1, 100)
        val newAb = if (abilityIdSet) abilityId else curAb
        val newNat = if (natureIdSet) natureId else curNat
        val newItem = item?.trim() ?: curItem
        val newMoves = moveIds?.take(4) ?: curMoves
        val movesJson = JSONArray(newMoves).toString()
        val now = Instant.now().toString()

        val cv = ContentValues().apply {
            put(keyCol, profileId ?: resolvedGameId)
            put("form_id", formId)
            put("caught", if (newCaught) 1 else 0)
            put("shiny_caught", if (newShiny) 1 else 0)
            put("nickname", newNick)
            put("notes", newNotes)
            put("level", newLevel)
            if (newAb != null) put("ability_id", newAb) else putNull("ability_id")
            if (newNat != null) put("nature_id", newNat) else putNull("nature_id")
            put("item", newItem)
            put("move_ids_json", movesJson)
            put("updated_at", now)
        }
        db.insertWithOnConflict(table, null, cv, SQLiteDatabase.CONFLICT_REPLACE)

        TrackerEntry(
            gameId = resolvedGameId,
            formId = formId,
            caught = newCaught,
            shinyCaught = newShiny,
            nickname = newNick,
            notes = newNotes,
            level = newLevel,
            abilityId = newAb,
            natureId = newNat,
            item = newItem,
            moveIds = newMoves,
            profileId = profileId,
        )
    }

    override fun buildTeamMemberFromTracker(
        formId: Int,
        gameId: Int,
        slotIndex: Int,
        profileId: Int?,
    ): TeamMember? {
        val game = getGame(gameId)
        val mon = getPokemonForm(formId, gameId, profileId = profileId) ?: return null
        val ability = if (game.hasAbilities) {
            mon.caughtAbilityId?.let { abilitiesCache[it] } ?: mon.ability1
        } else null
        val nature = mon.caughtNatureId?.let { nid -> listNatures().firstOrNull { it.id == nid } }
        val moves = if (mon.caughtMoveIds.isNotEmpty()) {
            val allMoves = listMoves(game.generationId).associateBy { it.id }
            mon.caughtMoveIds.mapNotNull { allMoves[it] }.take(4)
        } else emptyList()

        return TeamMember(
            slotIndex = slotIndex,
            pokemon = mon,
            activeAbility = ability,
            nature = nature,
            moves = moves,
            item = mon.caughtItem,
        )
    }

    override fun getTrackerSummary(
        gameId: Int,
        regionalOnly: Boolean,
        profileId: Int?,
    ): TrackerSummary {
        val game = getGame(gameId)
        val useRegional = regionalOnly && !game.isGlobalCatalog
        val trackerGameId = if (game.isGlobalCatalog) LATEST_MAINLINE_GAME_ID else gameId
        val args = mutableListOf(game.generationId.toString())
        val sb = StringBuilder(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN COALESCE(ut.caught, 0) = 1 THEN 1 ELSE 0 END) AS caught,
                SUM(CASE WHEN COALESCE(ut.shiny_caught, 0) = 1 THEN 1 ELSE 0 END) AS shiny
            FROM pokemon_forms pf
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?
            """.trimIndent()
        )
        if (useRegional) {
            sb.append(" INNER JOIN regional_dex_entries rde ON rde.species_id = ps.id AND rde.game_id = ?")
            args.add(gameId.toString())
        }
        if (profileId != null) {
            sb.append(" LEFT JOIN profile_tracker ut ON ut.profile_id = ? AND ut.form_id = pf.id")
            args.add(profileId.toString())
        } else {
            sb.append(" LEFT JOIN user_tracker ut ON ut.game_id = ? AND ut.form_id = pf.id")
            args.add(trackerGameId.toString())
        }
        sb.append(" WHERE ps.id <= ? AND ps.debut_generation_id <= ? AND pf.debut_generation_id <= ? AND pf.is_default = 1")
        args.add(game.maxSpeciesId.toString())
        args.add(game.generationId.toString())
        args.add(game.generationId.toString())

        return db.rawQuery(sb.toString(), args.toTypedArray()).use { c ->
            if (c.moveToFirst()) {
                val total = c.getInt(0)
                val caught = if (c.isNull(1)) 0 else c.getInt(1)
                val shiny = if (c.isNull(2)) 0 else c.getInt(2)
                TrackerSummary(total = total, caught = caught, missing = total - caught, shiny = shiny)
            } else {
                TrackerSummary(0, 0, 0, 0)
            }
        }
    }

    override fun listTeams(gameId: Int): List<SavedTeam> {
        val resolvedGameId = if (gameId == ALL_GAMES_ID) LATEST_MAINLINE_GAME_ID else gameId
        val list = mutableListOf<SavedTeam>()
        db.rawQuery(
            """
            SELECT team_id, game_id, team_name, slots_json, updated_at
            FROM user_teams
            WHERE game_id = ?
            ORDER BY updated_at DESC, team_id DESC
            """.trimIndent(),
            arrayOf(resolvedGameId.toString()),
        ).use { c ->
            while (c.moveToNext()) {
                val slotsJson = c.getString(3) ?: "[]"
                val slots = parseSavedSlots(slotsJson)
                list.add(
                    SavedTeam(
                        teamId = c.getInt(0),
                        gameId = c.getInt(1),
                        teamName = c.getString(2),
                        slots = slots,
                        updatedAt = c.getString(4) ?: "",
                    )
                )
            }
        }
        return list
    }

    private fun parseSavedSlots(raw: String): List<SavedTeamSlot> = runCatching {
        val arr = JSONArray(raw)
        List(arr.length()) { idx ->
            val obj = arr.getJSONObject(idx)
            val moveIdsArr = obj.optJSONArray("move_ids")
            val moveIds = if (moveIdsArr != null) {
                List(moveIdsArr.length()) { moveIdsArr.getInt(it) }
            } else emptyList()
            SavedTeamSlot(
                formId = obj.getInt("form_id"),
                abilityId = if (obj.isNull("ability_id")) null else obj.optInt("ability_id").takeIf { it > 0 },
                natureId = if (obj.isNull("nature_id")) null else obj.optInt("nature_id").takeIf { it > 0 },
                item = obj.optString("item", ""),
                moveIds = moveIds,
            )
        }
    }.getOrDefault(emptyList())

    override fun saveTeam(
        gameId: Int,
        teamName: String,
        slots: List<SavedTeamSlot>,
        teamId: Int?,
    ): Int = synchronized(lock) {
        val resolvedGameId = if (gameId == ALL_GAMES_ID) LATEST_MAINLINE_GAME_ID else gameId
        val now = Instant.now().toString()
        val arr = JSONArray()
        for (slot in slots) {
            val obj = JSONObject().apply {
                put("form_id", slot.formId)
                if (slot.abilityId != null) put("ability_id", slot.abilityId) else put("ability_id", JSONObject.NULL)
                if (slot.natureId != null) put("nature_id", slot.natureId) else put("nature_id", JSONObject.NULL)
                put("item", slot.item)
                put("move_ids", JSONArray(slot.moveIds))
            }
            arr.put(obj)
        }
        val cleanName = teamName.trim().ifEmpty { "Equipo sin nombre" }
        val cv = ContentValues().apply {
            put("game_id", resolvedGameId)
            put("team_name", cleanName)
            put("slots_json", arr.toString())
            put("updated_at", now)
        }
        if (teamId != null) {
            db.update(
                "user_teams",
                cv,
                "team_id = ? AND game_id = ?",
                arrayOf(teamId.toString(), resolvedGameId.toString()),
            )
            teamId
        } else {
            db.insert("user_teams", null, cv).toInt()
        }
    }

    override fun deleteTeam(teamId: Int) {
        synchronized(lock) {
            db.delete("user_teams", "team_id = ?", arrayOf(teamId.toString()))
        }
    }
}
