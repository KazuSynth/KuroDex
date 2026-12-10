package com.kurodex.app.domain.engine

/**
 * Pure-Kotlin priority planner for normal & shiny sprite resolution.
 *
 * Guarantees TWO strict invariants:
 * 1. When [formId] != [speciesId] (Regional, Mega, Primal, Gigamax, Battle forms),
 *    [buildExactFormLocalKeys] and [buildExactFormOnlineUrls] ONLY contain keys for
 *    that specific [formId] — NEVER [speciesId]! That guarantees a cached base-species
 *    sprite in RAM can NEVER hijack an alternate form before the form's own asset or
 *    online artwork is loaded.
 * 2. When [shiny] is `true`, EVERY shiny candidate for the exact form is exhausted
 *    BEFORE falling back to a normal sprite or base-species sprite.
 */
object SpriteCandidatePlanner {
    private const val POKEAPI_SPRITES_BASE =
        "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon"

    /**
     * Strict local asset keys for THIS EXACT FORM ONLY (never falls back to base speciesId
     * when formId != speciesId, and never includes normal keys when shiny == true).
     */
    fun buildExactFormLocalKeys(
        relativePath: String,
        formId: Int? = null,
        speciesId: Int? = null,
        shiny: Boolean = false,
    ): List<String> {
        val keys = LinkedHashSet<String>()
        val targetId = when {
            formId != null && formId > 0 -> formId
            speciesId != null && speciesId > 0 -> speciesId
            else -> null
        }

        if (relativePath.isNotBlank()) {
            // Only accept relativePath if it matches shiny expectation
            val pathIsShiny = "/shiny/" in relativePath
            if (!shiny || pathIsShiny) {
                keys.add(relativePath)
            }
        }
        if (targetId != null) {
            if (shiny) {
                keys.add("official/shiny/$targetId.webp")
                keys.add("gen9/shiny/$targetId.webp")
            } else {
                keys.add("official/$targetId.webp")
                keys.add("gen9/$targetId.webp")
            }
        }
        return keys.toList()
    }

    /**
     * Exact-form PokéAPI HTTPS URLs (50/50 online support stored only in hidden temp cache).
     * Never falls back to base speciesId here — that belongs strictly to last-resort fallback.
     */
    fun buildExactFormOnlineUrls(
        formId: Int? = null,
        speciesId: Int? = null,
        shiny: Boolean = false,
    ): List<Pair<String, String>> {
        val targetId = when {
            formId != null && formId > 0 -> formId
            speciesId != null && speciesId > 0 -> speciesId
            else -> return emptyList()
        }
        return if (shiny) {
            listOf(
                "online/official/shiny/$targetId.png" to "$POKEAPI_SPRITES_BASE/other/official-artwork/shiny/$targetId.png",
                "online/home/shiny/$targetId.png" to "$POKEAPI_SPRITES_BASE/other/home/shiny/$targetId.png",
                "online/default/shiny/$targetId.png" to "$POKEAPI_SPRITES_BASE/shiny/$targetId.png",
            )
        } else {
            listOf(
                "online/official/$targetId.png" to "$POKEAPI_SPRITES_BASE/other/official-artwork/$targetId.png",
                "online/home/$targetId.png" to "$POKEAPI_SPRITES_BASE/other/home/$targetId.png",
                "online/default/$targetId.png" to "$POKEAPI_SPRITES_BASE/$targetId.png",
            )
        }
    }

    /**
     * Last-resort local fallback keys used ONLY after both bundled assets AND online PokéAPI
     * failed to produce a sprite for the exact form.
     */
    fun buildFallbackLocalKeys(
        formId: Int? = null,
        speciesId: Int? = null,
        shiny: Boolean = false,
    ): List<String> {
        val keys = LinkedHashSet<String>()
        // 1. If shiny failed for this form, try this exact form's normal sprite first
        if (shiny && formId != null && formId > 0) {
            keys.add("official/$formId.webp")
        }
        // 2. Only if the form itself has no sprite anywhere, fall back to base species
        if (speciesId != null && speciesId > 0 && speciesId != formId) {
            if (shiny) keys.add("official/shiny/$speciesId.webp")
            keys.add("official/$speciesId.webp")
        } else if (shiny && speciesId != null && speciesId > 0) {
            keys.add("official/$speciesId.webp")
        }
        return keys.toList()
    }

    // Backwards-compatible helpers for existing callers/tests
    fun buildPrimaryCacheKeys(
        relativePath: String,
        formId: Int? = null,
        speciesId: Int? = null,
        shiny: Boolean = false,
    ): List<String> = buildExactFormLocalKeys(relativePath, formId, speciesId, shiny)

    fun buildLocalCandidates(
        relativePath: String,
        formId: Int? = null,
        speciesId: Int? = null,
        shiny: Boolean = false,
    ): List<String> {
        val exact = buildExactFormLocalKeys(relativePath, formId, speciesId, shiny)
        val fallback = buildFallbackLocalKeys(formId, speciesId, shiny)
        return (exact + fallback).distinct()
    }

    fun buildOnlineUrls(
        formId: Int? = null,
        speciesId: Int? = null,
        shiny: Boolean = false,
    ): List<Pair<String, String>> = buildExactFormOnlineUrls(formId, speciesId, shiny)
}
